using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;

namespace ArchipelagoXIVNewChar.Windows;

internal sealed class MainWindow : Window
{
    private static readonly Vector4 Accent = new(.28f, .84f, .75f, 1);
    private static readonly Vector4 Gold = new(.95f, .73f, .39f, 1);
    private static readonly Vector4 Edge = new(.29f, .37f, .46f, .85f);
    private static readonly Vector4 Surface = new(.09f, .13f, .18f, .96f);
    private const ImGuiTableFlags ListFlags = ImGuiTableFlags.RowBg | ImGuiTableFlags.BordersInnerH
        | ImGuiTableFlags.SizingStretchProp | ImGuiTableFlags.ScrollY;
    private readonly Plugin plugin;
    private string password = "";
    private string checkFilter = "";
    private string? checkJobFilter;
    private string? checkCategoryFilter;
    private bool currentJobOnly;
    private bool compact;
    private Vector2 fullSize = new(720, 530);
    private Vector2 compactSize = new(340, 310);

    public MainWindow(Plugin plugin) : base("Archipelago XIV###FFXIV Archipelago")
    {
        this.plugin = plugin;
        Size = new Vector2(720, 530);
        SizeCondition = ImGuiCond.FirstUseEver;
    }

    public override void PreDraw()
    {
        ImGui.PushStyleColor(ImGuiCol.WindowBg, new Vector4(.047f, .067f, .094f, .96f));
        ImGui.PushStyleColor(ImGuiCol.TitleBg, Surface);
        ImGui.PushStyleColor(ImGuiCol.TitleBgActive, Surface);
        ImGui.PushStyleColor(ImGuiCol.Border, Edge);
        ImGui.PushStyleColor(ImGuiCol.Text, new Vector4(.94f, .96f, .99f, 1));
        ImGui.PushStyleColor(ImGuiCol.TextDisabled, new Vector4(.69f, .75f, .82f, 1));
        ImGui.PushStyleVar(ImGuiStyleVar.WindowRounding, 10);
        ImGui.PushStyleVar(ImGuiStyleVar.WindowBorderSize, 1);
        ImGui.PushStyleVar(ImGuiStyleVar.WindowPadding, new Vector2(16, 13));
    }

    public override void PostDraw()
    {
        ImGui.PopStyleVar(3);
        ImGui.PopStyleColor(6);
    }

    public override void Draw()
    {
        ImGui.PushStyleColor(ImGuiCol.FrameBg, Surface);
        ImGui.PushStyleColor(ImGuiCol.Tab, Surface);
        ImGui.PushStyleColor(ImGuiCol.TabHovered, new Vector4(.12f, .32f, .33f, 1));
        ImGui.PushStyleColor(ImGuiCol.TabActive, new Vector4(.12f, .28f, .29f, 1));
        ImGui.PushStyleColor(ImGuiCol.TableHeaderBg, new Vector4(.10f, .16f, .22f, 1));
        ImGui.PushStyleColor(ImGuiCol.TableRowBg, new Vector4(.075f, .11f, .15f, .90f));
        ImGui.PushStyleColor(ImGuiCol.TableRowBgAlt, Surface);
        ImGui.PushStyleColor(ImGuiCol.TableBorderLight, new Vector4(.22f, .29f, .36f, .65f));
        ImGui.PushStyleVar(ImGuiStyleVar.FramePadding, new Vector2(9, 6));
        ImGui.PushStyleVar(ImGuiStyleVar.FrameRounding, 5);
        ImGui.PushStyleVar(ImGuiStyleVar.ItemSpacing, new Vector2(9, 8));
        ImGui.PushStyleVar(ImGuiStyleVar.CellPadding, new Vector2(9, 5));
        try
        {
            if (ImGui.SmallButton(compact ? "Expand tracker" : "Compact tracker"))
            {
                if (compact)
                    compactSize = ImGui.GetWindowSize();
                else
                    fullSize = ImGui.GetWindowSize();
                compact = !compact;
                ImGui.SetWindowSize(compact ? compactSize : fullSize);
            }
            if (compact)
            {
                DrawCompact();
                return;
            }

            DrawConnection();
            if (plugin.Tracker.Active && plugin.Tracker.Seed is { } seed)
                DrawTracker(seed);
            else if (ImGui.CollapsingHeader("Settings"))
                DrawSettings();
        }
        finally
        {
            ImGui.PopStyleVar(4);
            ImGui.PopStyleColor(8);
        }
    }

    internal void DrawCompact()
    {
        var tracker = plugin.Tracker;
        var connected = tracker.Active && tracker.Status == "Connected";
        ImGui.TextColored(connected ? Accent : Gold, connected ? "Connected" : "Disconnected");
        ImGui.SameLine();
        var logic = connected ? plugin.LogicStatus : "Logic unavailable";
        ImGui.TextColored(logic == "In logic" ? Accent : Gold, logic);
        ImGui.Separator();
        if (!connected)
        {
            ImGui.TextDisabled("Connect to see available checks.");
            return;
        }

        var checks = plugin.DoableChecks().OrderBy(entry => CheckCategory(entry.Check) == "MSQ" ? 0 : 1);
        if (ImGui.BeginChild("Compact checklist", Vector2.Zero))
        {
            var any = false;
            foreach (var (check, _) in checks)
            {
                any = true;
                DrawCheckIcon(check.Kind);
                ImGui.SameLine();
                WrappedText(tracker.LocationName(check));
            }
            if (!any)
                ImGui.TextDisabled("No checks available yet.");
        }
        ImGui.EndChild();
    }

    private void DrawConnection()
    {
        var config = plugin.Configuration;
        var tracker = plugin.Tracker;
        if (tracker.Active)
        {
            if (!ImGui.BeginTable("Connection summary", 2, ImGuiTableFlags.SizingStretchProp))
                return;
            ImGui.TableSetupColumn("Status", ImGuiTableColumnFlags.WidthStretch);
            ImGui.TableSetupColumn("Action", ImGuiTableColumnFlags.WidthFixed);
            ImGui.TableNextColumn();
            if (tracker.Status == "Connected")
            {
                ImGui.PushStyleColor(ImGuiCol.Text, Accent);
                WrappedText("● Connected");
                ImGui.PopStyleColor();
                if (tracker.ConnectionAddress is { } endpoint)
                    ImGui.TextDisabled($"{config.Slot.Trim()} · {endpoint.Authority}");
            }
            else
                WrappedText(tracker.Status);

            ImGui.TableNextColumn();
            if (ImGui.Button("Disconnect"))
                tracker.Disconnect();
            ImGui.EndTable();
            ImGui.Spacing();
            return;
        }

        var address = Tracker.DisplayAddress(config.Address);
        ImGui.TextUnformatted("Server or room link");
        ImGui.SetNextItemWidth(-1);
        if (ImGui.InputTextWithHint("##Server", "Host:port or hosted room link", ref address, 512))
            config.Address = address;

        if (ImGui.BeginTable("Connection fields", 2, ImGuiTableFlags.SizingStretchSame))
        {
            ImGui.TableNextColumn();
            ImGui.TextUnformatted("Slot");
            ImGui.SetNextItemWidth(-1);
            var slot = config.Slot;
            if (ImGui.InputText("##Slot", ref slot, 128))
                config.Slot = slot;

            ImGui.TableNextColumn();
            ImGui.TextUnformatted("Password");
            ImGui.SetNextItemWidth(-1);
            ImGui.InputTextWithHint("##Password", "Optional", ref password, 256, ImGuiInputTextFlags.Password);
            ImGui.EndTable();
        }

        ImGui.PushStyleColor(ImGuiCol.Button, new Vector4(.10f, .40f, .37f, 1));
        ImGui.PushStyleColor(ImGuiCol.ButtonHovered, new Vector4(.14f, .51f, .47f, 1));
        ImGui.PushStyleColor(ImGuiCol.ButtonActive, new Vector4(.10f, .32f, .30f, 1));
        var connect = ImGui.Button("Connect", new Vector2(-1, 0));
        ImGui.PopStyleColor(3);
        if (connect)
        {
            tracker.Connect(config.Address, config.Slot, password, plugin.Character, plugin.FirstClass);
            password = "";
            config.Save();
        }
        if (!tracker.Active && tracker.Status != "Disconnected")
            WrappedText(tracker.Status);
        ImGui.Spacing();
    }

    private void DrawTracker(Seed seed)
    {
        if (!ImGui.BeginTabBar("Tracker views"))
            return;
        if (ImGui.BeginTabItem("Checks"))
        {
            DrawChecks(seed);
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Unlocks"))
        {
            DrawUnlocks(seed);
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Room"))
        {
            DrawRoom();
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Settings"))
        {
            DrawSettings();
            ImGui.EndTabItem();
        }
        ImGui.EndTabBar();
    }

    internal void DrawChecks(Seed seed)
    {
        var tracker = plugin.Tracker;
        var completed = seed.Checks.Count(check => tracker.IsChecked(check.Id));
        var job = plugin.Job;
        if (job.Length != 0)
        {
            var track = plugin.ActiveJobTrack;
            var cap = tracker.JobCap(track);
            var family = tracker.JobFamilyLabel(track);
            var status = cap == 0 ? "Job locked" : family == job ? $"Cap {cap}" : $"{family} cap {cap}";
            ImGui.TextDisabled($"{job} Lv. {plugin.Level}   ·   {status}");
        }
        ImGui.TextColored(Accent, $"{completed} / {seed.Checks.Length} checks complete");
        ImGui.PushStyleColor(ImGuiCol.PlotHistogram, Accent);
        ImGui.ProgressBar(completed / (float)Math.Max(1, seed.Checks.Length), new Vector2(-1, 7), "");
        ImGui.PopStyleColor();

        ImGui.SetNextItemWidth(-1);
        ImGui.InputTextWithHint("##Search checks", "Search checks, locations, or jobs", ref checkFilter, 128);

        var available = plugin.DoableChecks().ToArray();
        if (ImGui.BeginTable("Check filters", 3, ImGuiTableFlags.SizingStretchProp))
        {
            ImGui.TableSetupColumn("Job", ImGuiTableColumnFlags.WidthStretch, 1);
            ImGui.TableSetupColumn("Category", ImGuiTableColumnFlags.WidthStretch, 1);
            ImGui.TableSetupColumn("Current job", ImGuiTableColumnFlags.WidthFixed);
            ImGui.TableNextColumn();
            ImGui.BeginDisabled(currentJobOnly);
            DrawCheckFilter("##CheckJob", "All jobs", ref checkJobFilter, available.SelectMany(entry => entry.Jobs));
            ImGui.EndDisabled();
            ImGui.TableNextColumn();
            DrawCheckFilter("##CheckCategory", "All categories", ref checkCategoryFilter, seed.Checks.Select(CheckCategory));
            ImGui.TableNextColumn();
            ImGui.Checkbox("Current job", ref currentJobOnly);
            ImGui.EndTable();
        }

        if (seed.SyncedDuties)
            ImGui.TextDisabled("Sync required for duty bosses");
        if (!plugin.FateDetectionAvailable && seed.Checks.Any(check => check.Kind == "fate"))
            ImGui.TextDisabled("FATE detection unavailable");

        var selectedJob = currentJobOnly ? job : checkJobFilter;
        var checks = available
            .Where(entry => selectedJob == null || entry.Jobs.Contains(selectedJob))
            .Where(entry => checkCategoryFilter == null || CheckCategory(entry.Check) == checkCategoryFilter)
            .Select(entry => (Name: tracker.LocationName(entry.Check), Zone: tracker.CheckRegionName(entry.Check),
                entry.Check, entry.Jobs))
            .Where(entry => checkFilter.Length == 0 || MatchesFilter(entry.Name) ||
                MatchesFilter(entry.Check.Name) || MatchesFilter(entry.Zone) || MatchesFilter(entry.Check.Zone) ||
                entry.Jobs.Any(MatchesFilter) ||
                MatchesFilter(CheckCategory(entry.Check)))
            .ToArray();
        if (checks.Length == 0)
        {
            ImGui.TextWrapped(available.Length == 0
                ? "No checks available yet."
                : "No available checks match your filters.");
            return;
        }

        if (!ImGui.BeginTable("Available checks", 3, ListFlags))
            return;
        ImGui.TableSetupColumn("Check", ImGuiTableColumnFlags.WidthStretch, 2);
        ImGui.TableSetupColumn("Location", ImGuiTableColumnFlags.WidthStretch, 1);
        ImGui.TableSetupColumn("Jobs", ImGuiTableColumnFlags.WidthStretch, 1.25f);
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableHeadersRow();
        foreach (var category in checks.GroupBy(entry => CheckCategory(entry.Check))
                     .OrderBy(group => group.Key == "MSQ" ? 0 : group.Key == "Job quests" ? 1 : 2))
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn();
            ImGui.TextColored(Accent, category.Key);
            foreach (var (name, zone, check, jobs) in category)
            {
                ImGui.TableNextRow();
                ImGui.TableNextColumn();
                DrawCheckIcon(check.Kind);
                ImGui.SameLine();
                WrappedText(name);
                ImGui.TableNextColumn();
                WrappedText(zone);
                ImGui.TableNextColumn();
                WrappedText(string.Join(" / ", jobs));
                ImGui.TextDisabled($"Lv. {check.Level}");
            }
        }
        ImGui.EndTable();
    }

    private static void DrawCheckFilter(string id, string all, ref string? selected, IEnumerable<string> options)
    {
        ImGui.SetNextItemWidth(-1);
        if (!ImGui.BeginCombo(id, selected ?? all))
            return;
        if (ImGui.Selectable(all, selected == null))
            selected = null;
        foreach (var option in options.Distinct().Order(StringComparer.Ordinal))
        {
            if (ImGui.Selectable(option, selected == option))
                selected = option;
        }
        ImGui.EndCombo();
    }

    private static string CheckCategory(Check check) => check.Kind switch
    {
        "quest" => check.ActiveJobs is { Length: > 0 } ? "Job quests" : "MSQ",
        "attunement" => "Aetherytes",
        "fate" => "FATEs",
        "boss" or "duty_access" => "Duties",
        "craft" => "Crafting",
        "gather" => "Gathering",
        "fish" => "Fishing",
        _ => "Other",
    };

    private static void DrawCheckIcon(string kind)
    {
        var height = ImGui.GetTextLineHeight();
        var half = height * .32f;
        var center = ImGui.GetCursorScreenPos() + new Vector2(height * .5f);
        var line = ImGui.GetWindowDrawList();
        var color = ImGui.GetColorU32(kind is "quest" or "fate" ? Gold : Accent);
        switch (kind)
        {
            case "boss":
                var bone = ImGui.GetColorU32(new Vector4(.89f, .91f, .94f, 1));
                var hollow = ImGui.GetColorU32(new Vector4(.08f, .12f, .16f, 1));
                line.AddCircleFilled(center - new Vector2(0, half * .16f), half, bone);
                line.AddRectFilled(center + new Vector2(-half * .61f, 0), center + new Vector2(half * .61f, half), bone);
                line.AddCircleFilled(center - new Vector2(half * .4f, half * .08f), half * .24f, hollow);
                line.AddCircleFilled(center + new Vector2(half * .4f, -half * .08f), half * .24f, hollow);
                line.AddLine(center + new Vector2(0, half * .66f), center + new Vector2(0, half), hollow);
                break;
            case "fate":
                line.AddLine(center - new Vector2(half), center + new Vector2(half), color, 1.8f);
                line.AddLine(center + new Vector2(-half, half), center + new Vector2(half, -half), color, 1.8f);
                line.AddLine(center + new Vector2(-half, half * .25f), center + new Vector2(-half * .25f, half), color);
                line.AddLine(center + new Vector2(half, half * .25f), center + new Vector2(half * .25f, half), color);
                break;
            case "quest":
                line.AddCircle(center, half, color, 12, 1.5f);
                line.AddLine(center - new Vector2(0, half * .5f), center, color, 1.5f);
                line.AddCircleFilled(center + new Vector2(0, half * .48f), 1, color);
                break;
            case "attunement":
                line.AddQuadFilled(center - new Vector2(0, half * 1.35f), center + new Vector2(half * .65f, 0),
                    center + new Vector2(0, half * .62f), center - new Vector2(half * .65f, 0), color);
                line.AddLine(center + new Vector2(-half, half * .22f), center + new Vector2(0, half * 1.19f), color, 1.5f);
                line.AddLine(center + new Vector2(0, half * 1.19f), center + new Vector2(half, half * .22f), color, 1.5f);
                break;
            default:
                line.AddQuadFilled(center - new Vector2(0, half), center + new Vector2(half, 0),
                    center + new Vector2(0, half), center - new Vector2(half, 0), color);
                break;
        }
        ImGui.Dummy(new Vector2(height));
    }

    private bool MatchesFilter(string text) => text.Contains(checkFilter, StringComparison.OrdinalIgnoreCase);

    private static void WrappedText(string text)
    {
        ImGui.PushTextWrapPos(0);
        ImGui.TextUnformatted(text);
        ImGui.PopTextWrapPos();
    }

    internal void DrawUnlocks(Seed seed)
    {
        var tracker = plugin.Tracker;
        var unlocks = seed.Items.Keys.Where(id => tracker.HasItem(id) && tracker.IsUnlock(id))
            .Select(id => (Name: tracker.ItemName(id), Count: tracker.CountItem(id).ToString()))
            .OrderBy(item => item.Name, StringComparer.OrdinalIgnoreCase).ToArray();
        if (unlocks.Length == 0)
        {
            ImGui.TextDisabled("No unlocks received yet.");
            return;
        }
        var cellPadding = ImGui.GetStyle().CellPadding.X;
        var countWidth = MathF.Max(ImGui.CalcTextSize("Count").X,
            unlocks.Max(item => ImGui.CalcTextSize(item.Count).X)) + 2 * cellPadding;
        if (!ImGui.BeginTable("Received unlocks", 2, ListFlags | ImGuiTableFlags.PadOuterX))
            return;
        ImGui.TableSetupColumn("Unlock", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableSetupColumn("Count", ImGuiTableColumnFlags.WidthFixed, countWidth);
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableHeadersRow();
        foreach (var (name, count) in unlocks)
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn();
            WrappedText(name);
            ImGui.TableNextColumn();
            ImGui.TextUnformatted(count);
        }
        ImGui.EndTable();
    }

    internal void DrawRoom()
    {
        var tracker = plugin.Tracker;
        var web = plugin.RoomTracker;
        if (tracker.CanRequestRoomProgress)
        {
            ImGui.BeginDisabled(!tracker.RoomProgressRefreshReady);
            if (ImGui.Button("Refresh totals"))
                tracker.RequestRoomProgress();
            ImGui.EndDisabled();
        }
        var players = tracker.GetRoomRows(web.Players).ToArray();
        if (players.Length == 0)
        {
            ImGui.TextWrapped(web.Status.Length == 0 ? "Waiting for room progress." : web.Status);
            return;
        }
        var showProgress = players.Any(player => player.Checked.HasValue || player.GoalReached);
        if (!ImGui.BeginTable("Room players", showProgress ? 3 : 2, ListFlags))
            return;
        ImGui.TableSetupColumn("Player", ImGuiTableColumnFlags.WidthStretch, 2);
        ImGui.TableSetupColumn("Game", ImGuiTableColumnFlags.WidthStretch, 2);
        if (showProgress)
            ImGui.TableSetupColumn("Progress", ImGuiTableColumnFlags.WidthStretch, 1);
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableHeadersRow();
        var multipleTeams = players.Any(player => player.Team != players[0].Team);
        foreach (var (name, game, team, checkedCount, total, goalReached) in players)
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn();
            WrappedText(multipleTeams ? $"{name} · Team {team + 1}" : name);
            ImGui.TableNextColumn();
            WrappedText(game);
            if (!showProgress)
                continue;
            ImGui.TableNextColumn();
            var progress = checkedCount.HasValue ? $"{checkedCount} / {total}" : "";
            if (goalReached)
            {
                ImGui.TextColored(Accent, "Goal reached");
                if (progress.Length != 0)
                    ImGui.TextDisabled(progress);
            }
            else
                ImGui.TextUnformatted(progress.Length > 0 ? progress : "—");
        }
        ImGui.EndTable();
    }

    internal void DrawSettings()
    {
        var config = plugin.Configuration;
        var validateLevel = config.ValidateLevel;
        var showTrapImages = config.ShowTrapImages;
        var capChanged = ImGui.Checkbox("Validate level cap", ref validateLevel);
        var imagesChanged = ImGui.Checkbox("Show trap images", ref showTrapImages);
        if (capChanged || imagesChanged)
        {
            config.ValidateLevel = validateLevel;
            config.ShowTrapImages = showTrapImages;
            config.Save();
        }

        ImGui.BeginDisabled(!plugin.CanPreviewTrap);
        if (ImGui.Button("Test meme trap"))
            plugin.PreviewTrap();
        ImGui.EndDisabled();
    }
}
