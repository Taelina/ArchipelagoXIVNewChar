using System;
using System.Collections.Generic;
using System.Linq;
using Dalamud.Game.Chat;
using Dalamud.Game.ClientState;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.Types;
using Dalamud.Game.DutyState;
using Dalamud.Game.Text.SeStringHandling;
using Dalamud.Game.Text.SeStringHandling.Payloads;
using Dalamud.Hooking;
using Dalamud.Plugin.Services;
using FFXIVClientStructs.FFXIV.Client.Game.Fate;
using FFXIVClientStructs.FFXIV.Client.Game.Network;
using FFXIVClientStructs.FFXIV.Client.Game.UI;

namespace ArchipelagoXIVNewChar;

internal readonly record struct DutyQueueSettings(bool Backfilled, bool Unrestricted, bool LevelSync, bool Explorer);

internal sealed unsafe class GameplayChecks : IDisposable
{
    // Stable prototype check IDs in ffxiv_new_char/catalog.py.
    private const long BaseCheckId = 0xFF1400;
    private const uint Sastasha = 4;
    private const uint CaptainMadisonNameId = 1382;
    private const uint UnrestrictedParty = 4676;
    private const uint UnrestrictedPartyBonus = 4248;
    private const uint DutyLevelSynced = 11374;

    private static readonly (uint Territory, uint Aetheryte, long Check)[] LegacyAttunements =
    [
        (129, 8, BaseCheckId + 2),   // Limsa Lominsa
        (134, 52, BaseCheckId + 5), // Summerford Farms
        (138, 14, BaseCheckId + 6), // Aleport
        (132, 2, BaseCheckId + 31), // Gridania
        (148, 3, BaseCheckId + 32), // Bentbranch Meadows
        (130, 9, BaseCheckId + 33), // Ul'dah
        (141, 53, BaseCheckId + 34), // Black Brush Station
    ];

    private readonly Plugin plugin;
    private readonly IClientState client;
    private readonly IDutyState duty;
    private readonly IObjectTable objects;
    private readonly IPlayerState player;
    private readonly IChatGui chat;
    private readonly IPluginLog log;
    private readonly Func<uint, bool>? readAttunement;
    private readonly Func<uint, DutyQueueSettings?> readQueue;
    private readonly Hook<FateRewardHandler>? fateHook;
    private readonly Dictionary<(uint Territory, ushort Fate), (int Start, long Tick)> fateRewards = new();
    private bool? dutySynced;
    private bool dancingMadTrueRoute;
    private bool syncedUnrestricted;
    private bool madisonEngaged;
    private Seed? bossSeed;
    private uint bossDutyId;
    private Check[] activeBosses = [];
    private Check? successorEncounter;
    private Check? mandatoryDungeonBoss;
    private bool canProveWholeDungeon;
    private readonly Dictionary<uint, uint> livingBosses = new();
    private readonly Dictionary<uint, int> defeatedBosses = new();
    private readonly HashSet<long> observedEncounters = new();
    private bool joinedInProgress = true;
    private ulong attunementCharacter;
    private Seed? attunementSeed;
    private (uint Territory, uint Aetheryte, long Check)[] activeAttunements = [];
    private readonly HashSet<uint> unlockedAetherytes = new();
    private readonly HashSet<long> savedAttunements = new();

    public bool FateDetectionAvailable => fateHook != null;
    public bool HasDutySync => dutySynced ?? player.IsLevelSynced;

    private delegate void FateRewardHandler(FateManager* manager, FateRewardPacket* packet);

    public GameplayChecks(Plugin plugin, IClientState client, IDutyState duty,
        IChatGui chat, IObjectTable objects, IPlayerState player, IGameInteropProvider interop, IPluginLog log,
        Func<uint, bool>? attunement = null, Func<uint, DutyQueueSettings?>? dutyQueue = null)
    {
        this.plugin = plugin;
        this.client = client;
        this.duty = duty;
        this.objects = objects;
        this.player = player;
        this.chat = chat;
        this.log = log;
        readAttunement = attunement;
        readQueue = dutyQueue ?? ReadQueue;

        var address = FateManager.Addresses.HandleFateRewardPacket.Value;
        if (address != 0)
        {
            fateHook = interop.HookFromAddress<FateRewardHandler>(address, OnFateReward);
            try
            {
                fateHook.Enable();
            }
            catch (Exception exception)
            {
                fateHook.Dispose();
                fateHook = null;
                log.Error(exception, "Could not enable FATE completion detection.");
            }
        }
        else
        {
            log.Warning("FATE checks are unavailable because the FATE reward handler could not be resolved.");
        }

        client.ZoneInit += OnZoneInit;
        duty.DutyStarted += OnDutyStarted;
        duty.DutyCompleted += OnDutyCompleted;
        duty.DutyWiped += OnDutyWiped;
        chat.LogMessage += OnLogMessage;
    }

    public void Update()
    {
        ObserveAttunements();
        var dutyId = duty.ContentFinderCondition.RowId;
        if (plugin.Tracker.Seed is not { } seed)
        {
            canProveWholeDungeon = false;
            return;
        }
        if (dutyId == 0)
            return;

        if (seed != bossSeed || dutyId != bossDutyId)
        {
            bossSeed = seed;
            bossDutyId = dutyId;
            activeBosses = seed.Checks.Where(check => check.Kind == "boss" && check.GameDuty == dutyId).ToArray();
            successorEncounter = activeBosses.FirstOrDefault(check => check.SuccessorEnemy != 0);
            mandatoryDungeonBoss = activeBosses.FirstOrDefault(check => check.DutyClearProvesBoss);
        }
        if (activeBosses.Length == 0)
            return;
        if (canProveWholeDungeon && mandatoryDungeonBoss is { } firstBoss)
            canProveWholeDungeon = plugin.ReportBlocker(firstBoss) == null && plugin.Tracker.Blocker(firstBoss) == null;

        foreach (var actor in objects)
        {
            if (dutyId == 1094 && actor is IBattleNpc { IsTargetable: true, CurrentHp: > 0 } phaseThree &&
                phaseThree.NameId is 6052 or 7691 && (phaseThree.StatusFlags & StatusFlags.InCombat) != 0)
                dancingMadTrueRoute = true;

            if (actor is IBattleNpc boss && activeBosses.Any(check => check.BossEnemies.Contains(boss.NameId)))
            {
                if (boss.IsTargetable && boss.CurrentHp > 0)
                    livingBosses[boss.EntityId] = boss.NameId;
                else if (boss.CurrentHp == 0 && livingBosses.Remove(boss.EntityId))
                    ObserveBossDefeat(boss.NameId);
            }

            // Aiatar's entrance can remove Hellbender before a zero-HP frame is visible.
            if (dutyId == 8 && actor is IBattleNpc { NameId: 1279, IsTargetable: true } &&
                livingBosses.Any(entry => entry.Value == 1286))
            {
                foreach (var id in livingBosses.Where(entry => entry.Value == 1286).Select(entry => entry.Key).ToArray())
                    livingBosses.Remove(id);
                ObserveBossDefeat(1286);
            }

            if (dutyId == Sastasha && actor is IBattleNpc
                    { NameId: CaptainMadisonNameId, IsTargetable: true, CurrentHp: > 0 })
                madisonEngaged = true;

            // Thanatos enters combat only after the alliance clears all three Atomos lanes.
            if (successorEncounter is { } gauntlet &&
                actor is IBattleNpc { IsTargetable: true, CurrentHp: > 0 } successor &&
                successor.NameId == gauntlet.SuccessorEnemy &&
                (successor.StatusFlags & StatusFlags.InCombat) != 0 &&
                gauntlet.BossEnemies.Any(id => defeatedBosses.ContainsKey(id) || livingBosses.ContainsValue(id)) &&
                observedEncounters.Add(gauntlet.Id))
                ReportBoss(gauntlet);

            // Madison flees. The targetable key is spawned as a result of the second clear.
            if (madisonEngaged && actor.IsTargetable &&
                activeBosses.FirstOrDefault(check => check.BossResultObject != 0 &&
                    check.BossResultObject == actor.BaseId) is { } result)
            {
                madisonEngaged = false;
                ReportBoss(result);
            }
        }
    }

    private void ObserveBossDefeat(uint nameId)
    {
        defeatedBosses[nameId] = defeatedBosses.GetValueOrDefault(nameId) + 1;
        foreach (var check in activeBosses.Where(check => check.BossEnemies.Contains(nameId)))
        {
            // The repeated encounters cannot be ordered reliably in a backfilled run.
            if (joinedInProgress && activeBosses.Count(other => other.BossEnemies.Contains(nameId)) > 1)
                continue;
            if (check.SuccessorEnemy == 0 && check.BossEnemies.GroupBy(id => id).All(group =>
                    defeatedBosses.GetValueOrDefault(group.Key) >= group.Count()) &&
                observedEncounters.Add(check.Id))
                ReportBoss(check);
        }
    }

    private void ObserveAttunements()
    {
        var character = plugin.Character;
        if (character == 0 || !client.IsLoggedIn)
        {
            attunementCharacter = 0;
            return;
        }

        var state = readAttunement == null ? UIState.Instance() : null;
        if (state == null && readAttunement == null)
        {
            attunementCharacter = 0;
            return;
        }

        var seed = plugin.Tracker.Seed;
        if (attunementCharacter != character || !ReferenceEquals(attunementSeed, seed))
        {
            attunementCharacter = character;
            attunementSeed = seed;
            unlockedAetherytes.Clear();
            savedAttunements.Clear();
            if (seed is null)
            {
                activeAttunements = [];
                return;
            }

            var mapped = seed.Checks.Where(check => check.Kind == "attunement" && check.AetheryteId != 0)
                .Select(check => (Territory: check.TerritoryId, Aetheryte: check.AetheryteId, Check: check.Id));
            var legacy = LegacyAttunements.Where(entry => seed.Checks.Any(check =>
                check.Id == entry.Check && check.Kind == "attunement" && check.AetheryteId == 0));
            activeAttunements = mapped.Concat(legacy).ToArray();
            foreach (var (_, aetheryte, check) in activeAttunements)
            {
                if (readAttunement?.Invoke(aetheryte) ?? state->IsAetheryteUnlocked(aetheryte))
                {
                    unlockedAetherytes.Add(aetheryte);
                    savedAttunements.Add(check);
                }
            }
            return;
        }

        foreach (var (territory, aetheryte, check) in activeAttunements)
        {
            if (client.TerritoryType == territory &&
                (readAttunement?.Invoke(aetheryte) ?? state->IsAetheryteUnlocked(aetheryte)) &&
                unlockedAetherytes.Add(aetheryte))
                Report(check, "attunement");
        }
    }

    public void ReconcileAttunements(Seed seed)
    {
        var tracker = plugin.Tracker;
        var character = plugin.Character;
        if (attunementCharacter != character || !ReferenceEquals(attunementSeed, seed))
            return;

        foreach (var check in seed.Checks)
        {
            if (!savedAttunements.Contains(check.Id) || tracker.IsChecked(check.Id) || tracker.IsPending(check.Id))
                continue;
            if (seed.Regions?.TryGetValue(check.Zone, out var zoneKey) == true && !tracker.HasItem(zoneKey))
                continue;
            tracker.Report(check, character);
        }
    }

    private void OnZoneInit(ZoneInitEventArgs args) => EnterZone(args.ContentFinderCondition.RowId);

    internal void EnterZone(uint dutyId)
    {
        fateRewards.Clear();
        dutySynced = null;
        syncedUnrestricted = false;
        ResetEncounter();
        observedEncounters.Clear();
        joinedInProgress = true;
        canProveWholeDungeon = false;
        if (dutyId == 0)
            return;

        if (readQueue(dutyId) is { } queue)
        {
            joinedInProgress = queue.Backfilled;
            canProveWholeDungeon = !joinedInProgress && plugin.Tracker.CanReport(plugin.Character);
            syncedUnrestricted = queue.Unrestricted && queue.LevelSync;
            dutySynced = !queue.Explorer && (!queue.Unrestricted || queue.LevelSync);
        }
    }

    private static DutyQueueSettings? ReadQueue(uint dutyId)
    {
        // Snapshot the matched queue's settings, not the editable Duty Finder settings.
        var finder = ContentsFinder.Instance();
        if (finder == null || finder->QueueInfo.PoppedQueueEntry.Id != dutyId)
            return null;
        ref var queue = ref finder->QueueInfo;
        return new DutyQueueSettings(queue.PoppedContentIsInProgress, queue.PoppedContentIsUnrestrictedParty,
            queue.PoppedContentIsLevelSync, queue.PoppedContentIsExplorerMode);
    }

    private void OnDutyStarted(IDutyStateEventArgs args)
    {
        if (args.ContentFinderCondition.RowId == 0)
            return;

        joinedInProgress = false;
        canProveWholeDungeon = plugin.Tracker.CanReport(plugin.Character);
    }

    private void OnLogMessage(ILogMessage message)
    {
        // These are successful result messages, some of which can name another player.
        var productionKind = message.LogMessageId switch
        {
            >= 1156 and <= 1159 => "craft",
            1049 or 1050 or 1053 or 1054 => "gather",
            3512 or 3559 or 3576 or 3577 => "fish",
            _ => null,
        };
        if (productionKind != null)
        {
            OnProductionSuccess(message, productionKind);
            return;
        }

        if (duty.ContentFinderCondition.RowId == 0)
            return;

        switch (message.LogMessageId)
        {
            case UnrestrictedParty:
            case UnrestrictedPartyBonus:
                // The queue may explicitly allow both unrestricted parties and level sync.
                dutySynced = syncedUnrestricted;
                break;
            case DutyLevelSynced:
                dutySynced = true;
                break;
        }
    }

    private void OnProductionSuccess(ILogMessage message, string kind)
    {
        if (plugin.Tracker.Seed is not { } seed || !plugin.Tracker.CanReport(plugin.Character))
            return;

        if (message.SourceEntity is { } source &&
            (!source.IsPlayer || source.Name.ExtractText() != player.CharacterName ||
             source.HomeWorldId != 0 && source.HomeWorldId != player.HomeWorld.RowId))
            return;

        // The LogMessage item macro reads lnum1. Other arguments can be quantities
        // or fish measurements and may numerically match real item IDs.
        var resultItem = 0u;
        if (message.TryGetIntParameter(0, out var value) && value > 0)
            resultItem = (uint)value % 1_000_000;
        else if (message.TryGetStringParameter(0, out var text))
            resultItem = SeString.Parse(text.Data.Span).Payloads.OfType<ItemPayload>().FirstOrDefault()?.ItemId ?? 0;
        if (resultItem == 0)
            return;

        var spearfishing = message.LogMessageId is 3576 or 3577;
        foreach (var check in seed.Checks.Where(check => check.Kind == kind && check.Spearfishing == spearfishing))
        {
            var itemId = kind == "craft" ? check.CraftResult : check.ItemId;
            if (itemId == resultItem && plugin.ReportBlocker(check) == null)
                plugin.Tracker.Report(check, plugin.Character);
        }
    }

    private void OnDutyWiped(IDutyStateEventArgs args)
    {
        ResetEncounter();
        // Keep completed encounters in the same instance and discard incomplete pulls.
        foreach (var check in activeBosses.Where(check => check.GameDuty == args.ContentFinderCondition.RowId &&
                     observedEncounters.Contains(check.Id)))
        {
            foreach (var group in check.BossEnemies.GroupBy(id => id))
                defeatedBosses[group.Key] = Math.Max(defeatedBosses.GetValueOrDefault(group.Key), group.Count());
        }
    }

    private void ResetEncounter()
    {
        dancingMadTrueRoute = false;
        livingBosses.Clear();
        defeatedBosses.Clear();
        madisonEngaged = false;
    }

    private void OnDutyCompleted(IDutyStateEventArgs args)
    {
        if (plugin.Tracker.Seed is not { } seed || args.ContentFinderCondition.RowId == 0)
            return;

        // The Stage 2 ending in Dancing Mad also triggers a duty completion.
        if (args.ContentFinderCondition.RowId == 1094 && !dancingMadTrueRoute)
            return;

        // A full optional dungeon clear also proves mandatory encounters that end
        // with a scripted escape. Backfilled runs can only use explicit observations.
        foreach (var check in seed.Checks.Where(check => check.Kind == "boss" &&
                     check.GameDuty == args.ContentFinderCondition.RowId &&
                     (check.IsFinalBoss || check.DutyClearProvesBoss && !joinedInProgress && canProveWholeDungeon)))
            ReportBoss(check);
    }

    private void ReportBoss(Check check)
    {
        if (plugin.Tracker.Seed is { } seed && (!seed.SyncedDuties || HasDutySync))
            Report(check.Id, "boss");
    }

    private void OnFateReward(FateManager* manager, FateRewardPacket* packet)
    {
        try
        {
            if (packet != null && (packet->Flags & FateRewardFlag.Success) != 0)
            {
                var fate = manager == null ? null : manager->GetFateById(packet->FateId);
                RecordFate(packet->FateId, fate == null ? 0 : fate->StartTimeEpoch);
            }
        }
        catch (Exception exception)
        {
            log.Error(exception, "Could not read the FATE completion.");
        }
        finally
        {
            fateHook!.Original(manager, packet);
        }
    }

    private void RecordFate(ushort fateId, int startTime)
    {
        var key = (Territory: client.TerritoryType, Fate: fateId);
        var now = Environment.TickCount64;
        if (fateRewards.TryGetValue(key, out var previous) &&
            (startTime > 0 && startTime == previous.Start ||
             (startTime <= 0 || previous.Start <= 0) && now - previous.Tick < 5000))
            return;

        fateRewards[key] = (startTime, now);
        var tracker = plugin.Tracker;
        if (!tracker.CanReport(plugin.Character) || tracker.Seed is not { } seed)
            return;

        var zone = plugin.Zone;
        var check = seed.Checks.FirstOrDefault(check => check.Kind == "fate" &&
            (check.TerritoryId == 0 ? check.Zone == zone : check.TerritoryId == key.Territory) &&
            !tracker.IsChecked(check.Id) && !tracker.IsPending(check.Id));
        if (check != null && plugin.ReportBlocker(check) == null)
            tracker.Report(check, plugin.Character);
    }

    private void Report(long id, string kind)
    {
        var tracker = plugin.Tracker;
        if (!tracker.CanReport(plugin.Character) || tracker.Seed is not { } seed)
            return;

        var check = seed.Checks.FirstOrDefault(check => check.Id == id && check.Kind == kind);
        if (check != null && plugin.ReportBlocker(check) == null)
            tracker.Report(check, plugin.Character);
    }

    public void Dispose()
    {
        client.ZoneInit -= OnZoneInit;
        duty.DutyStarted -= OnDutyStarted;
        duty.DutyCompleted -= OnDutyCompleted;
        duty.DutyWiped -= OnDutyWiped;
        chat.LogMessage -= OnLogMessage;
        fateHook?.Dispose();
    }
}
