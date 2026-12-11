using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text.Json;
using System.Threading;
using Dalamud.Game;
using Dalamud.Game.Command;
using Dalamud.Game.Gui.Dtr;
using Dalamud.Game.Text;
using Dalamud.Game.Text.SeStringHandling;
using Dalamud.Interface.Windowing;
using Dalamud.IoC;
using Dalamud.Plugin;
using Dalamud.Plugin.Services;
using Lumina.Excel.Sheets;
using ArchipelagoXIVNewChar.Windows;

namespace ArchipelagoXIVNewChar;

public sealed class Plugin : IDalamudPlugin
{
    [PluginService] internal static IDalamudPluginInterface PluginInterface { get; private set; } = null!;
    [PluginService] private static ICommandManager Commands { get; set; } = null!;
    [PluginService] private static IClientState ClientState { get; set; } = null!;
    [PluginService] private static IPlayerState PlayerState { get; set; } = null!;
    [PluginService] private static IDataManager Data { get; set; } = null!;
    [PluginService] private static IFramework Framework { get; set; } = null!;
    [PluginService] private static IUnlockState Unlocks { get; set; } = null!;
    [PluginService] private static IDutyState Duty { get; set; } = null!;
    [PluginService] private static IChatGui Chat { get; set; } = null!;
    [PluginService] private static IToastGui Toast { get; set; } = null!;
    [PluginService] private static ITextureProvider Textures { get; set; } = null!;

    [PluginService] private static IGameInteropProvider Interop { get; set; } = null!;
    [PluginService] private static IPluginLog Log { get; set; } = null!;
    [PluginService] private static IObjectTable Objects { get; set; } = null!;
    [PluginService] private static IDtrBar DtrBar { get; set; } = null!;

    private const string Command = "/apxiv";
    private readonly WindowSystem windows = new("FFXIV New Character");
    private readonly MainWindow main;
    private readonly GameplayChecks gameplayChecks;
    private readonly TrapMemeOverlay trapMemes;
    private readonly IDtrBarEntry serverBar;
    private readonly Dictionary<string, Quest[]> quests = new();
    private readonly Dictionary<uint, (string Code, uint Parent)> jobs;
    private readonly Func<int> readLevel;
    private readonly Func<uint, int> readUnlockedJobLevel;
    private readonly Func<string> readZone;
    private readonly Func<uint, bool> questCompleted;
    private readonly Func<uint, bool> dutyUnlocked;
    private DateTime nextScan;
    private DateTime nextTrap;
    private int previewTrapRequested;
    private bool previewTrapActive;
    private string? previousWarning;
    private string? serverBarLabel;
    internal string LogicStatus => serverBarLabel is "In logic" or "Out of logic"
        ? serverBarLabel : "Logic unavailable";
    private string? serverBarTooltip;

    internal Configuration Configuration { get; }
    internal Tracker Tracker { get; }
    internal WebTracker RoomTracker { get; } = new(message => WriteDiagnostic(message, true));
    internal bool FateDetectionAvailable => gameplayChecks.FateDetectionAvailable;
    internal ulong Character => PlayerState.IsLoaded ? PlayerState.ContentId : 0;
    internal string FirstClass => PlayerState.IsLoaded
        ? jobs.GetValueOrDefault(PlayerState.FirstClass.RowId).Code ?? ""
        : "";
    internal string Job => PlayerState.IsLoaded
        ? jobs.GetValueOrDefault(PlayerState.ClassJob.RowId).Code ?? ""
        : "";
    internal string ActiveJobTrack => PlayerState.IsLoaded ? ResolveJobTrack(PlayerState.ClassJob.RowId, Job) : "";
    internal int Level => PlayerState.IsLoaded ? readLevel() : 0;
    internal bool CanPreviewTrap => !trapMemes.IsBusy && Volatile.Read(ref previewTrapRequested) == 0;
    internal void PreviewTrap() => Interlocked.Exchange(ref previewTrapRequested, 1);

    internal string Zone => readZone();

    private string ResolveJobTrack(uint jobId, string job)
    {
        var track = Tracker.JobTrack(job);
        if (job != track || Tracker.HasJobTrack(track) || job.Length == 0 || !Tracker.IsJobAllowed(job))
            return track;
        var parent = jobs.GetValueOrDefault(jobs.GetValueOrDefault(jobId).Parent).Code;
        return parent is { Length: > 0 } && Tracker.HasJobTrack(parent) ? parent : track;
    }

    private static string ReadZone()
    {
        if (Duty.ContentFinderCondition is { RowId: > 0 } duty &&
            Data.GetExcelSheet<ContentFinderCondition>(ClientLanguage.English).TryGetRow(duty.RowId, out var content))
            return content.Name.ToString();
        if (!Data.GetExcelSheet<TerritoryType>(ClientLanguage.English)
                .TryGetRow(ClientState.TerritoryType, out var territory))
            return "";
        var name = territory.PlaceName.ValueNullable?.Name.ToString() ?? "";
        if (name.StartsWith("Limsa Lominsa", StringComparison.Ordinal))
            return "Limsa Lominsa";
        if (name.StartsWith("Ul'dah", StringComparison.Ordinal))
            return "Ul'dah";
        return name switch
        {
            "New Gridania" or "Old Gridania" => "Gridania",
            "Foundation" or "The Pillars" => "Ishgard",
            _ => name,
        };
    }

    public Plugin() : this(Data.GetExcelSheet<ClassJob>(ClientLanguage.English).ToDictionary(
        row => row.RowId, row => (row.Abbreviation.ToString(), row.ClassJobParent.RowId)),
        () => PlayerState.ClassJob.IsValid ? PlayerState.GetClassJobLevel(PlayerState.ClassJob.Value) : 0,
        ReadZone, IsQuestCompleted, IsDutyUnlocked)
    {
        if (Data.Language != ClientLanguage.English)
            Tracker.DisplayNames = GameNames.FromGameData(Data);
    }

    internal Plugin(Dictionary<uint, (string Code, uint Parent)> jobs, Func<int> readLevel, Func<string> readZone,
        Func<uint, bool> questCompleted, Func<uint, bool> dutyUnlocked,
        Func<uint, bool>? attunement = null,
        Func<uint, DutyQueueSettings?>? dutyQueue = null,
        HttpMessageHandler? trapHandler = null,
        Func<uint, int>? readUnlockedJobLevel = null)
    {
        this.jobs = jobs;
        this.readLevel = readLevel;
        this.readUnlockedJobLevel = readUnlockedJobLevel ?? ReadUnlockedJobLevel;
        this.readZone = readZone;
        this.questCompleted = questCompleted;
        this.dutyUnlocked = dutyUnlocked;
        Configuration = PluginInterface.GetPluginConfig() as Configuration ?? LoadLegacyConfiguration();
        Tracker = new Tracker(Configuration, WriteDiagnostic, WriteUnlockChat);
        trapMemes = new TrapMemeOverlay(Textures, Toast, Log, trapHandler);
        gameplayChecks = new GameplayChecks(this, ClientState, Duty, Chat, Objects, PlayerState, Interop, Log,
            attunement, dutyQueue);
        main = new MainWindow(this);
        serverBar = DtrBar.Get("Archipelago XIV");
        serverBar.OnClick = _ => main.IsOpen = true;
        SetServerBar("Offline", "Open /apxiv to connect.");
        windows.AddWindow(main);
        Commands.AddHandler(Command, new CommandInfo((_, _) => main.Toggle())
        {
            HelpMessage = "Open the Archipelago tracker.",
        });
        PluginInterface.UiBuilder.Draw += windows.Draw;
        PluginInterface.UiBuilder.Draw += trapMemes.Draw;
        PluginInterface.UiBuilder.OpenMainUi += main.Toggle;
        PluginInterface.UiBuilder.OpenConfigUi += main.Toggle;
        Framework.Update += Update;
    }

    private static Configuration LoadLegacyConfiguration()
    {
        var oldConfig = Path.Combine(PluginInterface.ConfigFile.DirectoryName!, "SamplePlugin.json");
        if (!File.Exists(oldConfig))
            return new Configuration();

        try
        {
            using var stream = File.OpenRead(oldConfig);
            if (JsonSerializer.Deserialize<Configuration>(stream) is { } config)
            {
                config.Save();
                return config;
            }
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or JsonException)
        {
            Log.Warning(exception, "Could not import the previous plugin configuration.");
        }
        return new Configuration();
    }

    private void Update(IFramework framework)
    {
        gameplayChecks.Update();
        Tracker.Update(Character);
        RoomTracker.Update(Tracker.TrackerLink ?? "");
        if (!trapMemes.IsBusy)
        {
            previewTrapActive = Interlocked.Exchange(ref previewTrapRequested, 0) != 0;
            if (previewTrapActive)
                trapMemes.Show("Archipelago meme trap preview");
        }
        if (!Tracker.CanReport(Character))
        {
            SetServerBar(Tracker.Active ? "Waiting" : "Offline",
                Tracker.Active ? Tracker.Status : "Open /apxiv to connect.");
            if (!previewTrapActive)
                trapMemes.Clear();
            previousWarning = null;
            return;
        }

        if (!Configuration.ShowTrapImages && !previewTrapActive)
            trapMemes.Clear();
        if (!trapMemes.IsBusy && DateTime.UtcNow >= nextTrap && Tracker.TakeTrap(Character) is { } trap)
        {
            if (Configuration.ShowTrapImages)
                trapMemes.Show(trap);
            else
                Toast.ShowNormal(trap);
            Log.Information("Archipelago trap. {Message}", trap);
            nextTrap = DateTime.UtcNow.AddSeconds(3);
        }

        if (DateTime.UtcNow < nextScan)
            return;

        nextScan = DateTime.UtcNow.AddSeconds(1);
        var seed = Tracker.Seed!;
        foreach (var check in seed.Checks.Where(check => check.Kind == "quest"))
        {
            if (Tracker.IsChecked(check.Id) || Tracker.IsPending(check.Id) || Tracker.Blocker(check) != null)
                continue;

            if (check.QuestId != 0)
            {
                if (questCompleted(check.QuestId) ||
                    check.QuestAliases?.Any(questCompleted) == true)
                    Tracker.Report(check, Character);
                continue;
            }

            if (!quests.TryGetValue(check.Name, out var rows))
            {
                rows = Data.GetExcelSheet<Quest>(ClientLanguage.English)
                    .Where(quest => quest.Name.ToString() == check.Name).ToArray();
                quests[check.Name] = rows;
            }

            if (rows.Length == 1 && Unlocks.IsQuestCompleted(rows[0]))
                Tracker.Report(check, Character);
        }

        foreach (var check in seed.Checks.Where(check => check.Kind == "duty_access" && check.GameDuty != 0))
        {
            if (!Tracker.IsChecked(check.Id) && !Tracker.IsPending(check.Id) &&
                Tracker.Blocker(check) == null &&
                dutyUnlocked(check.GameInstance))
                Tracker.Report(check, Character);
        }
        gameplayChecks.ReconcileAttunements(seed);

        var zone = Zone;
        var job = Job;
        var cap = Tracker.JobCap(ActiveJobTrack);
        string? warning = job.Length == 0 ? null
            : cap == 0 ? $"{job} is locked in this seed."
            : Level > cap ? $"Level {Level} exceeds your {Tracker.JobFamilyLabel(ActiveJobTrack)} cap of {cap}."
            : null;

        var dutyId = Duty.ContentFinderCondition.RowId;
        var contentCheck = seed.Checks.FirstOrDefault(check => check.Items.Length > 0 &&
            (check.Kind == "attunement" && check.Zone == zone ||
             check.Kind == "boss" && dutyId != 0 && check.GameDuty == dutyId));
        if (seed.Regions?.TryGetValue(zone, out var zoneKey) == true && !Tracker.HasItem(zoneKey))
            warning = warning == null ? $"{Tracker.RegionName(zone)} is locked."
                : $"{warning} {Tracker.RegionName(zone)} is locked.";
        else if (contentCheck != null && Tracker.Blocker(contentCheck) is { } contentWarning)
            warning = warning == null ? contentWarning : $"{warning} {contentWarning}";

        if (warning != null && warning != previousWarning)
            Log.Warning("{Message}", warning);
        previousWarning = warning;
        UpdateServerBar(seed, zone, dutyId);
    }

    private void UpdateServerBar(Seed seed, string zone, uint dutyId)
    {
        var job = Job;
        var track = ActiveJobTrack;
        var cap = Tracker.JobCap(track);
        var level = Level;
        var territory = ClientState.TerritoryType;
        var duty = dutyId == 0 ? null : seed.Checks.FirstOrDefault(check =>
            check.Kind == "boss" && check.GameDuty == dutyId);
        var synced = dutyId == 0 || !seed.SyncedDuties || gameplayChecks.HasDutySync;
        bool IsLocal(Check check) => dutyId != 0
            ? check.Kind == "boss" && check.GameDuty == dutyId
            : check.Kind != "boss" && (check.TerritoryId != 0 ? check.TerritoryId == territory : check.Zone == zone);

        string? blocker = string.IsNullOrEmpty(job) || level == 0 ? "Waiting for your current job."
            : !Tracker.IsJobAllowed(job) || cap == 0 ? $"{job} is locked in this seed."
            : Configuration.ValidateLevel && level > cap ? $"{job} is over its level cap of {cap}."
            : seed.Regions?.TryGetValue(zone, out var zoneKey) == true && !Tracker.HasItem(zoneKey)
                ? $"{Tracker.RegionName(zone, territory)} is locked."
            : null;
        if (blocker == null && dutyId != 0)
        {
            blocker = duty == null ? "This duty is outside the seed."
                : Tracker.Blocker(duty)
                  ?? (!duty.MatchesJob(job, track) ? $"Requires {Tracker.JobLabel(duty)}."
                      : Math.Min(level, cap) < duty.Level ? $"This duty requires level {duty.Level} and enough cap."
                      : !synced ? "This seed requires a synced duty." : null);
        }
        else if (blocker == null && seed.StartingRegions is { Length: > 0 } startingRegions &&
                 !startingRegions.Contains(zone) && seed.Regions?.ContainsKey(zone) != true &&
                 !seed.Checks.Any(IsLocal))
            blocker = "This area is outside the seed.";

        var lines = new List<string> { zone.Length == 0 ? "Archipelago" : Tracker.RegionName(zone, territory, dutyId) };
        if (blocker != null)
            lines.Add(blocker);
        var local = synced ? DoableChecks().Where(entry => IsLocal(entry.Check)).ToArray() : [];
        if (local.Length == 0)
            lines.Add("No available checks here.");
        else
        {
            const int limit = 8;
            lines.Add("Available checks");
            foreach (var (check, jobs) in local.Take(limit))
                lines.Add($"{Tracker.LocationName(check)}  [{string.Join("/", jobs)}]");
            if (local.Length > limit)
                lines.Add($"+{local.Length - limit} more in /apxiv");
        }
        SetServerBar(blocker == null ? "In logic" : "Out of logic", string.Join('\n', lines));
    }

    private void SetServerBar(string label, string tooltip)
    {
        if (serverBarLabel != label)
        {
            serverBar.Text = new SeStringBuilder().AddIcon(BitmapFontIcon.OrangeDiamond).AddText($" {label}").Build();
            serverBarLabel = label;
        }
        if (serverBarTooltip != tooltip)
        {
            serverBar.Tooltip = new SeStringBuilder().AddText($"{tooltip}\nClick to open the Archipelago tracker.").Build();
            serverBarTooltip = tooltip;
        }
    }

    private static void WriteDiagnostic(string message, bool error)
    {
        if (error)
            Log.Error("{Message}", message);
        else
            Log.Information("{Message}", message);
    }

    private static void WriteUnlockChat(ItemChatMessage message) =>
        Chat.Print(new XivChatEntry
        {
            Type = XivChatType.PvPTeam,
            Name = new SeStringBuilder().AddUiForeground("◆ Archipelago", 39).Build(),
            Message = new SeStringBuilder().AddUiForeground(message.Player, 39)
                .AddText(message.Action).AddUiForeground(message.Item, message.IsLevelCap ? (ushort)63 : (ushort)69)
                .AddText(message.Other ?? "").Build(),
        });

    private static bool IsQuestCompleted(uint id) =>
        Data.GetExcelSheet<Quest>().TryGetRow(id, out var quest) && Unlocks.IsQuestCompleted(quest);

    private static bool IsDutyUnlocked(uint id) =>
        Data.GetExcelSheet<InstanceContent>().TryGetRow(id, out var instance) &&
        Unlocks.IsInstanceContentUnlocked(instance);

    private static int ReadUnlockedJobLevel(uint id) =>
        Data.GetExcelSheet<ClassJob>().TryGetRow(id, out var job) && Unlocks.IsClassJobUnlocked(job)
            ? PlayerState.GetClassJobLevel(job)
            : 0;

    internal IEnumerable<(Check Check, string[] Jobs)> DoableChecks()
    {
        if (Tracker.Seed is not { } seed || !Tracker.CanReport(Character))
            yield break;

        var activeJob = PlayerState.ClassJob.RowId;
        var readyJobs = new List<(string Job, string Track, int Level)>();
        foreach (var (id, (job, _)) in jobs)
        {
            if (string.IsNullOrEmpty(job) || !Tracker.IsJobAllowed(job))
                continue;
            var track = ResolveJobTrack(id, job);
            var cap = Tracker.JobCap(track);
            if (cap == 0)
                continue;
            var level = id == activeJob ? Level : readUnlockedJobLevel(id);
            if (level > 0 && (!Configuration.ValidateLevel || level <= cap))
                readyJobs.Add((job, track, Math.Min(level, cap)));
        }
        readyJobs.Sort((left, right) => StringComparer.Ordinal.Compare(left.Job, right.Job));

        foreach (var check in seed.Checks)
        {
            var supported = check.Kind switch
            {
                "fate" => FateDetectionAvailable,
                "duty_access" => check.GameDuty != 0,
                "quest" or "attunement" or "boss" or "craft" or "gather" or "fish" => true,
                _ => false,
            };
            if (!supported || Tracker.IsChecked(check.Id) || Tracker.IsPending(check.Id) ||
                Tracker.Blocker(check) != null)
                continue;
            if (seed.Regions?.TryGetValue(check.Zone, out var zoneKey) == true && !Tracker.HasItem(zoneKey))
                continue;
            var eligibleJobs = readyJobs.Where(job => job.Level >= check.Level && check.MatchesJob(job.Job, job.Track))
                .Select(job => job.Job).ToArray();
            if (eligibleJobs.Length > 0)
                yield return (check, eligibleJobs);
        }
    }

    internal string? ReportBlocker(Check check)
    {
        if (!Tracker.CanReport(Character))
            return "Connect on the bound character to report checks.";
        if (!Tracker.IsJobAllowed(Job))
            return $"{Job} is locked in this seed.";
        if (!check.MatchesJob(Job, ActiveJobTrack))
            return $"Requires {Tracker.JobLabel(check)}.";
        if (Level < check.Level)
            return $"Requires level {check.Level}.";
        var cap = Tracker.JobCap(ActiveJobTrack);
        var requiredCap = Math.Max(1, check.Level);
        if (cap < requiredCap)
            return $"Needs {Tracker.JobFamilyLabel(ActiveJobTrack)} cap {requiredCap}.";
        if (Configuration.ValidateLevel && Level > cap)
            return $"Current level exceeds the cap of {cap}.";
        var wrongLocation = check.Kind == "boss" && check.GameDuty != 0
            ? Duty.ContentFinderCondition.RowId != check.GameDuty
            : check.TerritoryId != 0 ? ClientState.TerritoryType != check.TerritoryId : Zone != check.Zone;
        if (wrongLocation)
            return $"Report from {Tracker.CheckRegionName(check)}.";
        return null;
    }

    public void Dispose()
    {
        Framework.Update -= Update;
        PluginInterface.UiBuilder.Draw -= windows.Draw;
        PluginInterface.UiBuilder.Draw -= trapMemes.Draw;
        PluginInterface.UiBuilder.OpenMainUi -= main.Toggle;
        PluginInterface.UiBuilder.OpenConfigUi -= main.Toggle;
        Commands.RemoveHandler(Command);
        serverBar.Remove();
        windows.RemoveAllWindows();
        gameplayChecks.Dispose();
        trapMemes.Dispose();
        RoomTracker.Dispose();
        Tracker.Dispose();
    }
}
