namespace ArchipelagoXIVNewChar;

// The client uses Dalamud to save configuration. Tests keep the same run state in memory.
internal sealed class Configuration
{
    public string ClientId { get; } = Guid.NewGuid().ToString();
    public Dictionary<string, ulong> Characters { get; } = new();
    public Dictionary<string, HashSet<long>> PendingChecks { get; } = new();
    public Dictionary<string, int> TrapCursors { get; } = new();
    public void Save() { }
}
