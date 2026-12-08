using System;
using System.Collections.Generic;
using Dalamud.Configuration;

namespace ArchipelagoXIVNewChar;

[Serializable]
public class Configuration : IPluginConfiguration
{
    public int Version { get; set; }
    public string Address { get; set; } = "localhost:38281";
    public string Slot { get; set; } = "";
    public string ClientId { get; set; } = Guid.NewGuid().ToString();
    public bool ValidateLevel { get; set; } = true;
    public bool ShowTrapImages { get; set; } = true;
    public string TrackerUrl { get; set; } = "";
    public Dictionary<string, ulong> Characters { get; set; } = new();
    public Dictionary<string, HashSet<long>> PendingChecks { get; set; } = new();
    public Dictionary<string, int> TrapCursors { get; set; } = new();

    public void Save() => Plugin.PluginInterface.SavePluginConfig(this);
}
