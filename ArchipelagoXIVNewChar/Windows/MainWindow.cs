using System;
using System.Linq;
using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;

namespace ArchipelagoXIVNewChar.Windows;

internal sealed class MainWindow(Plugin plugin) : Window("ArchipelagoXIVNewChar###FFXIV Archipelago")
{
    private string password = "";
    private string checkFilter = "";
    private bool hideChecked = true;
    private bool currentJobOnly;
    private string? trackerLink;

    public override void Draw()
    {
        var config = plugin.Configuration;
        var tracker = plugin.Tracker;
        if (!tracker.Active)
        {
            var address = config.Address;
            var slot = config.Slot;
            if (ImGui.InputText("Server", ref address, 512))
                config.Address = address;
            if (ImGui.InputText("Slot", ref slot, 128))
                config.Slot = slot;
            ImGui.InputText("Password", ref password, 256, ImGuiInputTextFlags.Password);
            if (ImGui.Button("Connect"))
            {
                tracker.Connect(config.Address.Trim(), config.Slot, password, plugin.Character, plugin.FirstClass);
                password = "";
                config.Save();
            }
        }
        else if (ImGui.Button("Disconnect"))
        {
            tracker.Disconnect();
        }

        ImGui.TextWrapped(tracker.Status);
        var validateLevel = config.ValidateLevel;
        if (ImGui.Checkbox("Validate level cap", ref validateLevel))
        {
            config.ValidateLevel = validateLevel;
            config.Save();
        }
        var showTrapImages = config.ShowTrapImages;
        if (ImGui.Checkbox("Show trap images", ref showTrapImages))
        {
            config.ShowTrapImages = showTrapImages;
            config.Save();
        }

        ImGui.BeginDisabled(!plugin.CanPreviewTrap);
        if (ImGui.Button("Test meme trap"))
            plugin.PreviewTrap();
        ImGui.EndDisabled();

        if (ImGui.CollapsingHeader("Room tracker"))
        {
            trackerLink ??= config.TrackerUrl;
            ImGui.InputText("Tracker link", ref trackerLink, 512);
            if (ImGui.Button("Load room tracker"))
            {
                config.TrackerUrl = trackerLink.Trim();
                config.Save();
            }
            var room = plugin.RoomTracker;
            room.Update(config.TrackerUrl);
            if (room.Status.Length > 0)
                ImGui.TextWrapped(room.Status);
            foreach (var player in room.Players)
            {
                var name = player.Alias ?? $"Slot {player.Player}";
                var goal = player.GoalReached ? " · Goal reached" : "";
                ImGui.TextWrapped($"Team {player.Team + 1} · {name} · {player.Game} · {player.Checked}/{player.Total}{goal}");
            }
        }

        if (tracker.Seed is not { } seed)
            return;

        ImGui.Separator();
        var completed = seed.Checks.Count(check => tracker.IsChecked(check.Id));
        ImGui.TextUnformatted($"{completed}/{seed.Checks.Length} checks");
        var job = plugin.Job;
        var track = plugin.ActiveJobTrack;
        if (job.Length != 0)
        {
            var cap = tracker.JobCap(track);
            var status = cap == 0 ? "Locked in this seed" : $"Cap {cap}";
            var upgrade = job == track ? "" : $" · {track} track";
            ImGui.TextUnformatted($"{job} level {plugin.Level}{upgrade} · {status}");
        }
        if (ImGui.CollapsingHeader("Received items"))
        {
            foreach (var (id, _) in seed.Items.Where(item => tracker.HasItem(item.Key)))
                ImGui.TextUnformatted($"{tracker.ItemName(id)} ×{tracker.CountItem(id)}");
        }

        ImGui.Checkbox("Hide completed checks", ref hideChecked);
        ImGui.Checkbox("Current job only", ref currentJobOnly);
        ImGui.InputText("Search checks", ref checkFilter, 128);
        if (seed.SyncedDuties)
            ImGui.TextUnformatted("Duty bosses require level sync.");
        if (!plugin.FateDetectionAvailable)
            ImGui.TextWrapped("FATE detection is unavailable for this game build.");

        foreach (var check in seed.Checks)
        {
            var done = tracker.IsChecked(check.Id);
            if (done && hideChecked)
                continue;
            if (currentJobOnly && !check.MatchesJob(plugin.Job, track))
                continue;
            var name = tracker.LocationName(check);
            if (checkFilter.Length > 0 &&
                !name.Contains(checkFilter, StringComparison.OrdinalIgnoreCase) &&
                !check.Zone.Contains(checkFilter, StringComparison.OrdinalIgnoreCase) &&
                !check.JobLabel.Contains(checkFilter, StringComparison.OrdinalIgnoreCase))
                continue;
            var pending = tracker.IsPending(check.Id);
            var blocker = done || pending ? null : tracker.Blocker(check);
            if (!done && !pending && blocker == null && check.Kind is not ("quest" or "duty_access"))
                blocker = check.Kind is "boss" or "attunement" or "fate" or "craft" or "gather" or "fish"
                    ? plugin.ReportBlocker(check)
                    : "Automatic detection unavailable for this check type";
            var color = done ? new Vector4(.55f, .62f, .65f, 1) :
                blocker == null ? new Vector4(.54f, .87f, .68f, 1) : new Vector4(.95f, .73f, .41f, 1);

            ImGui.TextColored(color, name);
            ImGui.TextWrapped(done ? "Checked" : pending ? "Awaiting server confirmation" :
                blocker ?? "Ready (automatic detection)");
        }
    }
}
