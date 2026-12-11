using System.Reflection;
using ArchipelagoXIVNewChar.Windows;
using Dalamud.Game.Chat;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.Types;
using Dalamud.Game.Gui.Dtr;
using Lumina.Text.ReadOnly;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class GameplayTests
{
    private static Check Check(long id, string kind, string job = "MRD", long[]? items = null, long[]? checks = null) =>
        new(id, $"Check {id}", kind, "Limsa Lominsa", 1, job, items ?? [], checks ?? []);

    [Fact]
    public void ClickingServerBarOpensTrackerAndKeepsItOpen()
    {
        using var game = new PluginHarness();
        var field = typeof(Plugin).GetField("main", BindingFlags.Instance | BindingFlags.NonPublic)!;
        var window = Assert.IsType<MainWindow>(field.GetValue(game.Plugin));
        Assert.False(window.IsOpen);
        var click = Assert.IsType<Action<DtrInteractionEvent>>(game.ServerBarClick);
        click(default!);
        Assert.True(window.IsOpen);
        click(default!);
        Assert.True(window.IsOpen);
    }

    [Fact]
    public void RemovesServerBarEntryWhenPluginIsUnloaded()
    {
        var game = new PluginHarness();
        game.Dispose();
        Assert.True(game.ServerBarRemoved);
    }

    [Fact]
    public async Task ServerBarShowsLocalChecksAndUpdatesWhenZoneAndLevelGatesChange()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        Assert.Contains("Offline", game.ServerBarText!.TextValue);
        Assert.Contains(game.ServerBarText.Payloads, payload =>
            payload is Dalamud.Game.Text.SeStringHandling.Payloads.IconPayload);
        game.UnlockedJobLevels[3] = 5;
        await room.Seed(tracker,
            [Check(1, "quest") with { Name = "Local MSQ", QuestId = 301 },
             Check(2, "craft", "CUL") with { Name = "Local recipe" },
             Check(3, "quest") with { Name = "Gridania quest", Zone = "Gridania", QuestId = 302 }],
            received: [11]);
        game.Scan();
        Assert.Contains("In logic", game.ServerBarText!.TextValue);
        Assert.Contains("Local MSQ", game.ServerBarTooltip!.TextValue);
        Assert.Contains("Local recipe  [CUL]", game.ServerBarTooltip.TextValue);
        Assert.DoesNotContain("Gridania quest", game.ServerBarTooltip.TextValue);

        game.Zone = "Gridania";
        game.Territory = 132;
        game.Scan();
        Assert.Contains("Out of logic", game.ServerBarText.TextValue);
        Assert.Contains("Gridania is locked", game.ServerBarTooltip!.TextValue);
        await room.Items(11, 20);
        await room.Pump(tracker, () => tracker.HasItem(20));
        game.Scan();
        Assert.Contains("In logic", game.ServerBarText!.TextValue);
        Assert.Contains("Gridania quest", game.ServerBarTooltip!.TextValue);

        game.Level = 6;
        game.Scan();
        Assert.Contains("Out of logic", game.ServerBarText!.TextValue);
        game.Config.ValidateLevel = false;
        game.Scan();
        Assert.Contains("In logic", game.ServerBarText!.TextValue);
        tracker.Report(tracker.Seed!.Checks[2], game.Character);
        game.Scan();
        Assert.Contains("No available checks here", game.ServerBarTooltip!.TextValue);
    }

    [Fact]
    public async Task ServerBarChecksDutyUnlockAndSyncBeforeListingBosses()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Duty = 4;
        game.Zone = "Sastasha";
        await room.Seed(tracker,
            [Check(1, "boss", items: [55]) with { Name = "Sastasha boss", Zone = "Sastasha", DutyId = 4 },
             Check(2, "boss") with { Name = "Other duty boss", Zone = "Other duty", DutyId = 8 }]);
        game.Scan();
        Assert.Contains("Out of logic", game.ServerBarText!.TextValue);
        Assert.Contains("Needs Item 55", game.ServerBarTooltip!.TextValue);
        await room.Items(55);
        await room.Pump(tracker, () => tracker.HasItem(55));
        game.Scan();
        Assert.Contains("requires a synced duty", game.ServerBarTooltip!.TextValue);
        Assert.DoesNotContain("Sastasha boss", game.ServerBarTooltip.TextValue);
        game.Synced = true;
        game.Scan();
        Assert.Contains("In logic", game.ServerBarText!.TextValue);
        Assert.Contains("Sastasha boss", game.ServerBarTooltip!.TextValue);
        Assert.DoesNotContain("Other duty boss", game.ServerBarTooltip.TextValue);
    }

    [Fact]
    public async Task ExcludedUpgradesCannotUseAnAllowedBaseClassCap()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        var fate = Check(1, "fate");
        await room.Seed(tracker, [fate], allowedJobs: ["MRD"]);
        Assert.Equal(5, tracker.JobCap("MRD"));
        Assert.Null(game.Plugin.ReportBlocker(fate));
        Assert.Equal("MRD", tracker.JobFamilyLabel("MRD"));

        game.Job = 2; // Warrior
        game.Config.ValidateLevel = false;
        Assert.Equal("WAR", game.Plugin.ActiveJobTrack);
        Assert.Equal(0, tracker.JobCap("WAR"));
        Assert.Equal("WAR is locked in this seed.", game.Plugin.ReportBlocker(fate));
        Assert.Empty(game.Plugin.DoableChecks());
    }

    [Fact]
    public async Task AlternateCombatJobReportsSharedChecksUsingItsOwnCapAndDutySync()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        var quest = Check(1, "quest") with { QuestId = 300, JobTracks = ["MRD", "GLA"], Level = 15 };
        var fate = Check(2, "fate") with { JobTracks = ["MRD", "GLA"], Level = 15 };
        var access = Check(3, "duty_access", checks: [1]) with { DutyId = 4, JobTracks = ["MRD", "GLA"], Level = 15 };
        var boss = Check(4, "boss", checks: [3]) with { DutyId = 4, FinalBoss = true, JobTracks = ["MRD", "GLA"], Level = 15 };
        var warrior = Check(5, "quest") with { QuestId = 301, ActiveJobs = ["WAR"] };
        game.Job = 6;
        game.Level = 20;
        game.Quests.Add(300);
        game.DutyUnlocks.Add(4);
        game.Config.ValidateLevel = false;
        await room.Seed(tracker, [quest, fate, access, boss, warrior],
            allowedJobs: ["MRD", "WAR", "GLA", "PLD", "CUL"], jobCapItems: new() { ["GLA"] = 50 });
        Assert.Equal("GLA", game.Plugin.ActiveJobTrack);
        Assert.Equal("Requires WAR.", game.Plugin.ReportBlocker(warrior));
        Assert.Equal("Needs GLA / PLD cap 15.", game.Plugin.ReportBlocker(fate));
        game.Fate(22, 100);
        game.Scan();
        Assert.False(tracker.IsPending(1));
        Assert.False(tracker.IsPending(2));

        await room.Items(50, 50, 50);
        await room.Pump(tracker, () => tracker.JobCap("PLD") == 15);
        game.Scan();
        Assert.True(tracker.IsPending(1));
        Assert.True(tracker.IsPending(3));
        game.Config.ValidateLevel = true;
        game.Fate(22, 200);
        Assert.False(tracker.IsPending(2));
        game.Config.ValidateLevel = false;
        game.Job = 3;
        game.Fate(22, 300);
        Assert.False(tracker.IsPending(2));
        game.Job = 6;
        game.Fate(22, 400);
        Assert.True(tracker.IsPending(2));

        game.Duty = 4;
        game.ZoneIn();
        game.DutyEvent("DutyCompleted");
        Assert.False(tracker.IsPending(4));
        game.Synced = true;
        game.DutyEvent("DutyCompleted");
        Assert.True(tracker.IsPending(4));
    }

    [Fact]
    public async Task PersistentUnlocksWaitForSeedGatesAndCreditQuestAliases()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Quests.Add(301);
        game.DutyUnlocks.Add(8);
        game.Job = 2;
        game.Zone = "Gridania";
        await room.Seed(tracker,
            [Check(1, "quest", items: [20]) with { QuestId = 300, QuestAliases = [301] },
             Check(2, "duty_access", checks: [1]) with { DutyId = 4, InstanceId = 8 }]);
        game.Scan();
        Assert.False(tracker.IsPending(1));
        Assert.False(tracker.IsPending(2));
        Assert.Contains(("Warning", "Gridania is locked."), game.Logs);
        Assert.Empty(game.ChatLines);
        game.Scan();
        Assert.Single(game.Logs, entry => entry.Message == "Gridania is locked.");
        await room.Items(20);
        await room.Pump(tracker, () => tracker.HasItem(20));
        game.Scan();
        Assert.True(tracker.IsPending(1));
        Assert.True(tracker.IsPending(2));
        Assert.Equal("WAR", game.Plugin.Job);
        Assert.Equal("MRD", game.Plugin.ActiveJobTrack);
        Assert.Equal("MRD", game.Plugin.FirstClass);
    }

    [Fact]
    public async Task PersonalProductionAppliesJobLevelAndTerritoryAndCanCreditMultipleTargets()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Log(1156, 4847); // offline
        await room.Seed(tracker,
            [Check(1, "craft", "CUL") with { ItemId = 4847, TerritoryId = 129, Level = 3 },
             Check(2, "craft", "CUL") with { ItemId = 4847, TerritoryId = 129 },
             Check(3, "fish", "CUL") with { ItemId = 4847, Spearfishing = true },
             Check(4, "gather", "CUL") with { ItemId = 4847 }], received: [11]);
        var first = tracker.Seed!.Checks[0];
        Assert.Equal("Requires CUL.", game.Plugin.ReportBlocker(first));
        game.Job = 3;
        game.Level = 2;
        Assert.Equal("Requires level 3.", game.Plugin.ReportBlocker(first));
        game.Level = 6;
        Assert.Equal("Current level exceeds the cap of 5.", game.Plugin.ReportBlocker(first));
        game.Config.ValidateLevel = false;
        game.Territory = 130;
        Assert.Equal("Report from Limsa Lominsa.", game.Plugin.ReportBlocker(first));
        game.Log(1156, 4847);
        Assert.False(tracker.IsPending(2));
        game.Territory = 129;
        game.Log(1156, 4847, Player("Other", 7));
        game.Log(1156, 4847, Player("Player", 8));
        game.Log(1156);
        Assert.False(tracker.IsPending(1));
        game.Log(1157, 1_004_847, Player("Player", 7));
        Assert.True(tracker.IsPending(1));
        Assert.True(tracker.IsPending(2));
        game.Log(3559, 4847);
        Assert.False(tracker.IsPending(3));
        game.Log(3576, 4847);
        game.Log(1049, 4847);
        Assert.True(tracker.IsPending(3));
        Assert.True(tracker.IsPending(4));
        game.Character = 0;
        Assert.Equal(0, game.Plugin.Level);
        Assert.Equal("", game.Plugin.FirstClass);
        Assert.Equal("Connect on the bound character to report checks.", game.Plugin.ReportBlocker(first));
    }

    [Fact]
    public async Task FatesDeduplicatePacketsAndAttunementsAreCreditedOnFirstObservationInZone()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker,
            [Check(1, "attunement") with { TerritoryId = 129, AetheryteId = 10 },
             Check(0xFF1402, "attunement"), Check(2, "fate") with { TerritoryId = 129 }, Check(3, "fate")]);
        game.Attunements.Add(8);
        game.Tick();
        Assert.True(tracker.IsPending(0xFF1402));
        game.Attunements.Add(10);
        game.Territory = 130;
        game.Tick();
        Assert.False(tracker.IsPending(1));
        game.Territory = 129;
        game.Tick();
        Assert.True(tracker.IsPending(1));
        game.Fate(22, 100);
        game.Fate(22, 100);
        game.Fate(22, 0);
        Assert.True(tracker.IsPending(2));
        Assert.False(tracker.IsPending(3));
        game.Fate(22, 200);
        Assert.True(tracker.IsPending(3));
    }

    [Fact]
    public async Task RestoresSavedAttunementsAcrossZonesWhenSeedGatesOpen()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Job = 3;
        game.Attunements.UnionWith([10, 11, 12]);
        await room.Seed(tracker,
            [Check(1, "attunement") with { Zone = "Gridania", TerritoryId = 132, AetheryteId = 10 },
             Check(2, "attunement") with { TerritoryId = 135, AetheryteId = 11 },
             Check(3, "attunement") with { TerritoryId = 135, AetheryteId = 12 },
             Check(4, "attunement") with { TerritoryId = 135, AetheryteId = 13 }]);
        await room.Send("""[{"cmd":"RoomUpdate","checked_locations":[3]}]""");
        await room.Pump(tracker, () => tracker.IsChecked(3));
        game.Scan();
        Assert.False(tracker.IsPending(1));
        Assert.True(tracker.IsPending(2));
        Assert.False(tracker.IsPending(3));
        Assert.False(tracker.IsPending(4));

        await room.Items(20);
        await room.Pump(tracker, () => tracker.HasItem(20));
        game.Scan();
        Assert.True(tracker.IsPending(1));
        await room.Send("""[{"cmd":"RoomUpdate","checked_locations":[1,2,3]}]""");
        await room.Pump(tracker, () => tracker.IsChecked(1));
        game.Scan();
        Assert.All(new long[] { 1, 2, 3, 4 }, id => Assert.False(tracker.IsPending(id)));
    }

    [Fact]
    public async Task EachProductionActionRequiresItsOwnSeedJobUnlockEvenWithLevelValidationDisabled()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Config.ValidateLevel = false;
        await room.Seed(tracker,
            [Check(1, "craft", "CUL") with { Level = 0, ItemId = 4847 },
             Check(2, "gather", "MIN") with { Level = 0, ItemId = 4847 }],
            jobCapItems: new() { ["CUL"] = 11, ["MIN"] = 50 });
        game.Job = 3;
        game.Log(1156, 4847);
        Assert.False(tracker.IsPending(1));
        await room.Items(11);
        await room.Pump(tracker, () => tracker.HasItem(11));
        game.Log(1156, 4847);
        Assert.True(tracker.IsPending(1));

        game.Job = 7;
        game.Log(1049, 4847);
        Assert.False(tracker.IsPending(2));
        await room.Items(11, 50);
        await room.Pump(tracker, () => tracker.HasItem(50));
        game.Log(1049, 4847);
        Assert.True(tracker.IsPending(2));
    }

    [Fact]
    public async Task DungeonRequiresSyncAndTracksSeparateEncountersAcrossWipes()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Duty = 4;
        await room.Seed(tracker,
            [Check(1, "boss") with { DutyId = 4, Enemies = [100, 100] },
             Check(2, "boss") with { DutyId = 4, Enemies = [101], DutyClearProvesBoss = true },
             Check(3, "boss") with { DutyId = 4, FinalBoss = true },
             Check(4, "boss") with { DutyId = 4, EncounterObject = 80 }]);
        game.Queue = new(true, true, false, false);
        game.ZoneIn();
        game.DutyEvent("DutyCompleted");
        Assert.False(tracker.IsPending(3));
        game.Queue = new(false, true, true, false);
        game.ZoneIn();
        game.DutyEvent("DutyStarted");
        game.Log(4676);
        ulong hp = 5;
        game.Actors.Add(Boss(1, 100, () => hp));
        game.Tick();
        hp = 0;
        game.Tick();
        Assert.False(tracker.IsPending(1));
        game.DutyEvent("DutyWiped");
        hp = 5;
        game.Actors.Add(Boss(2, 100, () => hp));
        game.Tick();
        hp = 0;
        game.Tick();
        Assert.True(tracker.IsPending(1));
        game.Actors.Add(Boss(3, 1382, () => 10));
        game.Actors.Add(Boss(4, 500, () => 10, baseId: 80));
        game.Tick();
        Assert.True(tracker.IsPending(4));
        game.DutyEvent("DutyWiped");
        game.DutyEvent("DutyCompleted");
        Assert.True(tracker.IsPending(2));
        Assert.True(tracker.IsPending(3));
    }

    [Fact]
    public async Task LabyrinthSuccessorDoesNotAwardGauntletBeforeObservingItsEnemies()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Duty = 151;
        await room.Seed(tracker,
            [Check(1, "boss") with { DutyId = 151, Enemies = [501], SuccessorEnemy = 601 }], synced: false);
        game.ZoneIn();
        game.Actors.Add(Boss(1, 601, () => 10, status: StatusFlags.InCombat));
        game.Tick();
        Assert.False(tracker.IsPending(1));
        game.Actors.Insert(0, Boss(2, 501, () => 10));
        game.Tick();
        Assert.True(tracker.IsPending(1));
    }

    [Fact]
    public async Task DancingMadEarlyEndingCannotCreditTheFinalBoss()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Duty = 1094;
        await room.Seed(tracker,
            [Check(1, "boss") with { DutyId = 1094, FinalBoss = true }]);
        game.ZoneIn();
        game.DutyEvent("DutyCompleted");
        Assert.False(tracker.IsPending(1));
        game.Actors.Add(Boss(1, 6052, () => 10, status: StatusFlags.InCombat));
        game.Tick();
        game.DutyEvent("DutyCompleted");
        Assert.False(tracker.IsPending(1)); // no sync evidence
        game.Log(11374);
        game.DutyEvent("DutyCompleted");
        Assert.True(tracker.IsPending(1));
    }

    [Fact]
    public async Task BackfilledRunsCannotCreditRepeatedOrUnseenBossesFromWholeDutyCompletion()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Duty = 8;
        await room.Seed(tracker,
            [Check(1, "boss") with { DutyId = 8, Enemies = [101] },
             Check(2, "boss") with { DutyId = 8, Enemies = [101, 101] },
             Check(3, "boss") with { DutyId = 8, DutyClearProvesBoss = true },
             Check(4, "boss") with { DutyId = 8, FinalBoss = true }]);
        game.Queue = new(true, false, false, false);
        game.ZoneIn();
        var hp = 5u;
        game.Actors.Add(Boss(1, 101, () => hp));
        game.Tick();
        hp = 0;
        game.Tick();
        game.DutyEvent("DutyCompleted");
        Assert.False(tracker.IsPending(1));
        Assert.False(tracker.IsPending(2));
        Assert.False(tracker.IsPending(3));
        Assert.True(tracker.IsPending(4));
    }

    private static ILogMessageEntity Player(string name, ushort world) =>
        DalamudProxy.Create<ILogMessageEntity>((method, _) => method.Name switch
        {
            "get_IsPlayer" => true,
            "get_Name" => new ReadOnlySeString(System.Text.Encoding.UTF8.GetBytes(name)),
            "get_HomeWorldId" => world,
            _ => throw new NotSupportedException(method.Name),
        });

    private static IBattleNpc Boss(uint entity, uint name, Func<ulong> hp, uint baseId = 0,
        StatusFlags status = StatusFlags.None) => DalamudProxy.Create<IBattleNpc>((method, _) => method.Name switch
        {
            "get_EntityId" => entity, "get_NameId" => name, "get_CurrentHp" => (uint)hp(),
            "get_IsTargetable" => true, "get_BaseId" => baseId, "get_StatusFlags" => status,
            _ => throw new NotSupportedException(method.Name),
        });
}
