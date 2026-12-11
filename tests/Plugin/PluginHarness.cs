using System.Net;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using Dalamud.Game.Chat;
using Dalamud.Game.ClientState.Objects.Types;
using Dalamud.Game.DutyState;
using Dalamud.Game.Gui.Dtr;
using Dalamud.Game.Text;
using Dalamud.Game.Text.SeStringHandling;
using Dalamud.Interface;
using Dalamud.Plugin;
using Dalamud.Plugin.Services;
using Lumina.Excel;
using Lumina.Excel.Sheets;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Xunit;

[assembly: CollectionBehavior(DisableTestParallelization = true)]

namespace ArchipelagoXIVNewChar;

internal sealed class PluginHarness : IDisposable
{
    private readonly Dictionary<string, Delegate> events = new();
    public Configuration Config { get; } = new();
    public Plugin Plugin { get; }
    public List<XivChatEntry> ChatLines { get; } = [];
    public List<(string Level, string Message)> Logs { get; } = [];
    public List<string> Toasts { get; } = [];
    public HashSet<uint> Quests { get; } = [];
    public HashSet<uint> DutyUnlocks { get; } = [];
    public HashSet<uint> Attunements { get; } = [];
    public Dictionary<uint, int> UnlockedJobLevels { get; } = [];
    public List<IGameObject> Actors { get; } = [];
    public ulong Character { get; set; } = 42;
    public uint Job { get; set; } = 1;
    public int Level { get; set; } = 5;
    public string Zone { get; set; } = "Limsa Lominsa";
    public uint Territory { get; set; } = 129;
    public uint Duty { get; set; }
    public bool Synced { get; set; }
    public DutyQueueSettings? Queue { get; set; }
    public int Saves { get; private set; }
    public SeString? ServerBarText { get; private set; }
    public SeString? ServerBarTooltip { get; private set; }
    public Action<DtrInteractionEvent>? ServerBarClick { get; private set; }
    public bool ServerBarRemoved { get; private set; }
    public static RowRef<ContentFinderCondition> DutyRef(uint id) => new(null!, id, null);

    public PluginHarness(HttpMessageHandler? trapHandler = null, FileInfo? configFile = null)
    {
        var ui = Service<IUiBuilder>();
        DalamudFixture.SetService("PluginInterface", Service<IDalamudPluginInterface>((name, _) => name switch
        {
            "get_UiBuilder" => ui,
            "get_ConfigFile" => configFile,
            "GetPluginConfig" => configFile == null ? Config : null,
            "SavePluginConfig" => Save(),
            _ => throw new NotSupportedException(name),
        }));
        DalamudFixture.SetService("Commands", Service<ICommandManager>((_, _) => true));
        DalamudFixture.SetService("Framework", Service<IFramework>());
        var barEntry = Service<IDtrBarEntry>((name, args) =>
        {
            switch (name)
            {
                case "set_Text": ServerBarText = (SeString?)args[0]; break;
                case "set_Tooltip": ServerBarTooltip = (SeString?)args[0]; break;
                case "set_OnClick": ServerBarClick = (Action<DtrInteractionEvent>?)args[0]; break;
                case "Remove": ServerBarRemoved = true; break;
                default: throw new NotSupportedException(name);
            }
            return null;
        });
        DalamudFixture.SetService("DtrBar", Service<IDtrBar>((name, _) => name == "Get"
            ? barEntry : throw new NotSupportedException(name)));
        DalamudFixture.SetService("ClientState", Service<IClientState>((name, _) => name switch
        {
            "get_IsLoggedIn" => Character != 0,
            "get_TerritoryType" => Territory,
            _ => throw new NotSupportedException(name),
        }));
        DalamudFixture.SetService("PlayerState", Service<IPlayerState>((name, _) => name switch
        {
            "get_IsLoaded" => Character != 0,
            "get_ContentId" => Character,
            "get_FirstClass" => new RowRef<ClassJob>(null!, 1, null),
            "get_ClassJob" => new RowRef<ClassJob>(null!, Job, null),
            "get_IsLevelSynced" => Synced,
            "get_CharacterName" => "Player",
            "get_HomeWorld" => new RowRef<World>(null!, 7, null),
            _ => throw new NotSupportedException(name),
        }));
        DalamudFixture.SetService("Duty", Service<IDutyState>((name, _) => name == "get_ContentFinderCondition"
            ? DutyRef(Duty) : throw new NotSupportedException(name)));
        DalamudFixture.SetService("Chat", Service<IChatGui>((name, args) =>
        {
            Assert.Equal("Print", name);
            ChatLines.Add(Assert.IsType<XivChatEntry>(args[0]));
            return null;
        }));
        DalamudFixture.SetService("Toast", Service<IToastGui>((name, args) => Record(name, "ShowNormal", args, Toasts)));
        DalamudFixture.SetService("Log", Service<IPluginLog>((name, args) =>
        {
            if (args is [string, object?[] values] && values is [string message])
                Logs.Add((name, message));
            return null;
        }));
        DalamudFixture.SetService("Objects", Service<IObjectTable>((name, _) => name == "GetEnumerator"
            ? Actors.GetEnumerator() : throw new NotSupportedException(name)));
        Plugin = new Plugin(new() { [1] = ("MRD", 1), [2] = ("WAR", 1), [3] = ("CUL", 3), [4] = ("BLU", 4),
                [5] = ("GLA", 5), [6] = ("PLD", 5), [7] = ("MIN", 7) },
            () => Level, () => Zone, Quests.Contains, DutyUnlocks.Contains, Attunements.Contains, _ => Queue,
            trapHandler, id => UnlockedJobLevels.GetValueOrDefault(id));
    }

    private object? Save()
    {
        Saves++;
        return null;
    }

    private static object? Record(string name, string expected, object?[] args, List<string> messages)
    {
        Assert.Equal(expected, name);
        messages.Add(args[0]!.ToString()!);
        return null;
    }

    private T Service<T>(Func<string, object?[], object?>? handler = null) where T : class =>
        DalamudProxy.Create<T>((method, args) =>
        {
            var name = method.Name;
            if (name.StartsWith("add_"))
            {
                events[name[4..]] = (Delegate)args[0]!;
                return null;
            }
            if (name.StartsWith("remove_"))
            {
                events.Remove(name[7..]);
                return null;
            }
            return handler == null ? throw new NotSupportedException(name) : handler(name, args);
        });

    public void Raise(string name, params object?[] args) => events[name].DynamicInvoke(args);
    public void Tick() => Raise("Update", (object?)null);
    public void Scan()
    {
        typeof(Plugin).GetField("nextScan", System.Reflection.BindingFlags.NonPublic |
            System.Reflection.BindingFlags.Instance)!.SetValue(Plugin, DateTime.MinValue);
        Tick();
    }

    private GameplayChecks Detector => (GameplayChecks)typeof(Plugin).GetField("gameplayChecks",
        System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!.GetValue(Plugin)!;

    public void ZoneIn() => Detector.EnterZone(Duty);

    public void Fate(ushort id, int startTime)
    {
        const System.Reflection.BindingFlags fields =
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
        typeof(GameplayChecks).GetMethod("RecordFate", fields)!.Invoke(Detector, [id, startTime]);
    }

    public void DutyEvent(string name) => Raise(name, DalamudProxy.Create<IDutyStateEventArgs>((method, _) =>
        method.Name == "get_ContentFinderCondition" ? DutyRef(Duty) : throw new NotSupportedException(method.Name)));

    public void Log(uint id, int item = 0, ILogMessageEntity? actor = null) =>
        Raise("LogMessage", DalamudProxy.Create<ILogMessage>((method, args) =>
        {
            switch (method.Name)
            {
                case "get_LogMessageId": return id;
                case "get_SourceEntity": return actor;
                case "TryGetIntParameter": args[1] = item; return item != 0;
                case "TryGetStringParameter": args[1] = default(Lumina.Text.ReadOnly.ReadOnlySeString); return false;
                default: throw new NotSupportedException(method.Name);
            }
        }));

    public void Dispose() => Plugin.Dispose();
}

internal sealed class RoomServer : IAsyncDisposable
{
    public const string RoomId = "abcdefghijklmnopqrstuv";
    public const string TrackerId = "ABCDEFGHIJKLMNOPQRSTUV";
    private readonly CancellationTokenSource timeout = new(TimeSpan.FromSeconds(20));
    private readonly TaskCompletionSource finished = new(TaskCreationOptions.RunContinuationsAsynchronously);
    private readonly TaskCompletionSource<WebSocket> peer = new(TaskCreationOptions.RunContinuationsAsynchronously);
    private readonly WebApplication app;

    public RoomServer()
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.ConfigureKestrel(server => server.Listen(IPAddress.Loopback, 0));
        app = builder.Build();
        app.UseWebSockets();
        app.MapGet($"/ap/api/room_status/{RoomId}", (HttpContext context) => Results.Json(new
        {
            tracker = TrackerId, last_port = context.Request.Host.Port,
        }));
        app.MapGet($"/ap/api/static_tracker/{TrackerId}", () => Results.Content("""
            {"player_locations_total":[{"team":0,"player":1,"total_locations":10}],
             "player_game":[{"team":0,"player":1,"game":"FFXIV New Character"}]}
            """, "application/json"));
        app.MapGet($"/ap/api/tracker/{TrackerId}", () => Results.Content("""
            {"player_checks_done":[{"team":0,"player":1,"locations":[7,12]}],
             "aliases":[{"team":0,"player":1,"alias":null}]}
            """, "application/json"));
        app.MapGet("/", async (HttpContext context) =>
        {
            using var socket = await context.WebSockets.AcceptWebSocketAsync();
            peer.SetResult(socket);
            await finished.Task;
        });
    }

    public async Task Connect(Tracker tracker, ulong character = 42, string firstClass = "MRD", string password = "",
        bool sendRoomInfo = true, bool viaRoomPage = false)
    {
        await app.StartAsync(timeout.Token);
        var host = new Uri(app.Urls.Single()).Authority;
        var address = viaRoomPage ? $"{host}/ap/room/{RoomId}" : host;
        tracker.Connect(address, "Player", password, character, firstClass);
        await peer.Task.WaitAsync(timeout.Token);
        if (sendRoomInfo)
            await Send("""[{"cmd":"RoomInfo","seed_name":"test"}]""");
    }

    public async Task Seed(Tracker tracker, Check[] checks, bool synced = true, long[]? received = null,
        int schema = 1, ulong character = 42, string firstClass = "MRD", long[]? missing = null,
        bool viaRoomPage = false, bool advertisePlayers = false, string[]? allowedJobs = null,
        Dictionary<string, long>? jobCapItems = null)
    {
        await Connect(tracker, character, firstClass, viaRoomPage: viaRoomPage);
        var json = JsonSerializer.Serialize(new
        {
            cmd = "Connected", team = 0, slot = 1, checked_locations = Array.Empty<long>(),
            missing_locations = missing ?? checks.Select(check => check.Id).ToArray(),
            players = advertisePlayers ? new[]
            {
                new RoomMember(0, 1, "Marauder", "Player"), new RoomMember(0, 2, "Miner", "Second"),
                new RoomMember(0, 3, "Group", "Group"),
            } : null,
            slot_info = advertisePlayers ? new Dictionary<int, RoomSlot>
            {
                [1] = new("FFXIV New Character", 1), [2] = new("Other Game", 1), [3] = new("Group", 2),
                [4] = new("FFXIV New Character", 1),
            } : null,
            slot_data = new
            {
                schema, goal = 99999, synced_duties = synced, checks, allowed_jobs = allowedJobs,
                items = new Dictionary<long, string>
                {
                    [10] = "Marauder cap", [11] = "Culinarian cap", [20] = "Zone key",
                    [30] = "Meme trap", [0xFF1404] = "Sailor's Token",
                },
                cap_item = 10, craft_job_item = 11, job_cap_items = jobCapItems,
                regions = new Dictionary<string, long> { ["Gridania"] = 20 },
                trap_messages = new Dictionary<long, string> { [30] = "Meme" },
            },
        }, new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower });
        await Send($"[{json}]");
        await Items(received ?? []);
        await Pump(tracker, () => !tracker.Active || tracker.CanReport(character) &&
            (received is not { Length: > 0 } || tracker.HasItem(received[^1])), character);
    }

    public Task Items(params long[] ids) => Send(JsonSerializer.Serialize(new[]
    {
        new { cmd = "ReceivedItems", index = 0, items = ids.Select(item => new { item }) },
    }));

    public async Task Send(string json)
    {
        var socket = await peer.Task.WaitAsync(timeout.Token);
        var data = Encoding.UTF8.GetBytes(json);
        await socket.SendAsync(data.AsMemory(0, 1), WebSocketMessageType.Text, false, timeout.Token);
        await socket.SendAsync(data.AsMemory(1), WebSocketMessageType.Text, true, timeout.Token);
    }

    public async Task Pump(Tracker tracker, Func<bool> done, ulong character = 42)
    {
        while (!done())
        {
            tracker.Update(character);
            await Task.Delay(5, timeout.Token);
        }
    }

    public async Task<JsonElement> Receive(Tracker tracker, string command)
    {
        var socket = await peer.Task.WaitAsync(timeout.Token);
        while (true)
        {
            using var message = new MemoryStream();
            var buffer = new byte[4096];
            ValueWebSocketReceiveResult result;
            do
            {
                var reading = socket.ReceiveAsync(buffer.AsMemory(), timeout.Token).AsTask();
                await Pump(tracker, () => reading.IsCompleted);
                result = await reading;
                await message.WriteAsync(buffer.AsMemory(0, result.Count), timeout.Token);
            } while (!result.EndOfMessage);

            using var document = JsonDocument.Parse(message.ToArray());
            var packet = document.RootElement[0];
            if (packet.GetProperty("cmd").GetString() == command)
                return packet.Clone();
        }
    }

    public async ValueTask DisposeAsync()
    {
        finished.TrySetResult();
        await app.DisposeAsync();
        timeout.Dispose();
    }
}
