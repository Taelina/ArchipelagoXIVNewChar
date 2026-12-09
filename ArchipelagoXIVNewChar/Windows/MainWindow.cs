using System;
using System.Linq;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;

namespace ArchipelagoXIVNewChar.Windows;

internal sealed class MainWindow(Plugin plugin) : Window("ArchipelagoXIVNewChar###FFXIV Archipelago")
{
    private string password = "";
    private string checkFilter = "";
    private string? trackerLink;

    public override void Draw()
    {
        var config = plugin.Configuration;
        var tracker = plugin.Tracker;
        if (!tracker.Active)
        {
            var address = config.Address;
            var slot = config.Slot;
            if (ImGui.InputText("Server or room URL", ref address, 512))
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
            if (tracker.TrackerLink == null)
            {
                trackerLink ??= config.TrackerUrl;
                ImGui.InputText("Optional web tracker link", ref trackerLink, 512);
                if (ImGui.Button("Load room tracker"))
                {
                    config.TrackerUrl = trackerLink.Trim();
                    config.Save();
                }
            }
            var room = plugin.RoomTracker;
            if (room.Status.Length > 0)
                ImGui.TextWrapped(room.Status);
            foreach (var player in room.Players)
            {
                var name = player.Alias ?? $"Slot {player.Player}";
                var goal = player.GoalReached ? " · Goal reached" : "";
                ImGui.TextWrapped($"Team {player.Team + 1} · {name} · {player.Game} · {player.Checked}/{player.Total}{goal}");
            }
            if (room.Players.Length == 0 && tracker.Active)
            {
                foreach (var (member, game, goalReached) in tracker.RoomPlayers)
                {
                    var name = string.IsNullOrEmpty(member.Alias) ? member.Name : member.Alias;
                    var goal = goalReached ? " · Goal reached" : "";
                    ImGui.TextWrapped($"Team {member.Team + 1} · {name} · {game}{goal}");
                }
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
            var status = cap == 0 ? "Locked in this seed" : $"{tracker.JobFamilyLabel(track)} cap {cap}";
            ImGui.TextUnformatted($"{job} level {plugin.Level} · {status}");
        }
        if (ImGui.CollapsingHeader("Received items"))
        {
            foreach (var (id, _) in seed.Items.Where(item => tracker.HasItem(item.Key)))
                ImGui.TextUnformatted($"{tracker.ItemName(id)} ×{tracker.CountItem(id)}");
        }

        ImGui.InputText("Search checks", ref checkFilter, 128);
        if (seed.SyncedDuties)
            ImGui.TextUnformatted("Duty bosses require level sync.");
        if (!plugin.FateDetectionAvailable)
            ImGui.TextWrapped("FATE detection is unavailable for this game build.");

        var any = false;
        foreach (var check in plugin.DoableChecks())
        {
            var name = tracker.LocationName(check);
            if (checkFilter.Length > 0 &&
                !name.Contains(checkFilter, StringComparison.OrdinalIgnoreCase) &&
                !check.Zone.Contains(checkFilter, StringComparison.OrdinalIgnoreCase) &&
                !tracker.JobLabel(check).Contains(checkFilter, StringComparison.OrdinalIgnoreCase))
                continue;
            ImGui.TextUnformatted($"{name} · {check.Zone}");
            any = true;
        }
        if (!any)
            ImGui.TextWrapped(checkFilter.Length == 0
                ? "No checks available on this job at your current level."
                : "No available checks match your search.");
    }
}
