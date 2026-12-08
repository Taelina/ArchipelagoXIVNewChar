using System.Reflection;
using Dalamud.Plugin;

namespace ArchipelagoXIVNewChar;

// Model only the services used by a test. Unexpected calls fail instead of returning defaults.
public class DalamudProxy : DispatchProxy
{
    private Func<MethodInfo, object?[], object?> handler = null!;

    public static T Create<T>(Func<MethodInfo, object?[], object?> handler) where T : class
    {
        var service = Create<T, DalamudProxy>();
        ((DalamudProxy)(object)service).handler = handler;
        return service;
    }

    protected override object? Invoke(MethodInfo? method, object?[]? args) =>
        handler(method!, args ?? []);
}

internal static class DalamudFixture
{
    public static void SetService<T>(string name, T service) =>
        typeof(Plugin).GetProperty(name, BindingFlags.NonPublic | BindingFlags.Static)!.SetValue(null, service);

    public static void SetConfigSaving()
    {
        SetService("PluginInterface", DalamudProxy.Create<IDalamudPluginInterface>((method, _) =>
            method.Name == "SavePluginConfig" ? null : throw new NotSupportedException(method.Name)));
    }
}
