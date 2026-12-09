using System.Net;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class TrackerTests
{
    [Fact]
    public async Task AnnouncesTeamTransfersAndOnlyOneMessageForEachSelfSend()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker, [], advertisePlayers: true);
        await room.Send("""
            [{"cmd":"RoomUpdate","players":[{"team":0,"slot":1,"alias":"Marauder","name":"Player"},
               {"team":0,"slot":2,"alias":"Miner","name":"Second"},{"team":0,"slot":4,"alias":"Vanitas","name":"Fourth"}]},
             {"cmd":"DataPackage","data":{"games":{"FFXIV New Character":{"item_name_to_id":{"AST +5 Levels":54}}}}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":4,"item":{"item":54,"player":2,"location":106}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":1,"item":{"item":10,"player":1,"location":101}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":1,"item":{"item":30,"player":2,"location":102}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":2,"item":{"item":50,"player":1,"location":103}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":2,"item":{"item":51,"player":4,"location":104}},
             {"cmd":"PrintJSON","type":"ItemSend","receiving":2,"item":{"item":52,"player":2,"location":105}},
             {"cmd":"ReceivedItems","index":0,"items":[{"item":10,"player":1},{"item":30,"player":2}]}]
            """);
        await room.Receive(tracker, "GetDataPackage"); // Initial FFXIV catalog.
        var request = await room.Receive(tracker, "GetDataPackage");
        Assert.Equal("Other Game", request.GetProperty("games")[0].GetString());
        await room.Send("""
            [{"cmd":"DataPackage","data":{"games":{"Other Game":{"item_name_to_id":{"Silver Key":50,"Bronze Key":51,"Blue Key":52}}}}},
             {"cmd":"ReceivedItems","index":0,"items":[{"item":10,"player":1},{"item":30,"player":2}]}]
            """);
        await room.Pump(tracker, () => game.ChatLines.Count >= 6);
        Assert.Equal(new[] { "Miner sent AST +5 Levels to Vanitas",
            "Marauder got their Marauder cap", "Marauder received Meme trap from Miner",
            "Marauder sent Silver Key to Miner", "Vanitas sent Bronze Key to Miner", "Miner got their Blue Key" },
            game.ChatLines.Select(line => line.Message.TextValue));
        Assert.All(game.ChatLines, line => Assert.Contains("◆ Archipelago", line.Name.TextValue));
        Assert.Contains(game.ChatLines[0].Message.Payloads,
            payload => payload is Dalamud.Game.Text.SeStringHandling.Payloads.UIForegroundPayload { ColorKey: 63 });
        Assert.Contains(game.ChatLines[1].Message.Payloads,
            payload => payload is Dalamud.Game.Text.SeStringHandling.Payloads.UIForegroundPayload { ColorKey: 63 });
        Assert.Contains(game.ChatLines[3].Message.Payloads,
            payload => payload is Dalamud.Game.Text.SeStringHandling.Payloads.UIForegroundPayload { ColorKey: 69 });
    }

    [Theory]
    [InlineData("PLD", "GLA", "GLA / PLD")]
    [InlineData("MNK", "PGL", "PGL / MNK")]
    [InlineData("WAR", "MRD", "MRD / WAR")]
    [InlineData("DRG", "LNC", "LNC / DRG")]
    [InlineData("BRD", "ARC", "ARC / BRD")]
    [InlineData("WHM", "CNJ", "CNJ / WHM")]
    [InlineData("BLM", "THM", "THM / BLM")]
    [InlineData("SMN", "ACN", "ACN / SMN / SCH")]
    [InlineData("SCH", "ACN", "ACN / SMN / SCH")]
    [InlineData("NIN", "ROG", "ROG / NIN")]
    [InlineData("VPR", "VPR", "VPR")]
    public void NamesAndMatchesEverySharedJobTrackEvenForLegacySlots(string job, string track, string label)
    {
        using var tracker = new Tracker(new Configuration());
        var check = new Check(1, "Duty", "boss", "Duty", 30, track, [], []);
        Assert.Equal(track, tracker.JobTrack(job));
        Assert.Equal(label, tracker.JobFamilyLabel(job));
        Assert.Equal(label, tracker.JobLabel(check));
        Assert.True(check.MatchesJob(job, tracker.JobTrack(job)));
        var jobQuest = check with { ActiveJobs = [job] };
        Assert.Equal(job, tracker.JobLabel(jobQuest));
        Assert.False(jobQuest.MatchesJob("OTHER", track));
    }

    [Theory]
    [InlineData(0, "Player", "MRD", "localhost:38281", "Log in")]
    [InlineData(42, " ", "MRD", "localhost:38281", "Log in")]
    [InlineData(42, "Player", "", "localhost:38281", "Log in")]
    [InlineData(42, "Player", "MRD", "https://example.com", "Enter a server address")]
    [InlineData(42, "Player", "MRD", "ws://user@example.com", "Enter a server address")]
    [InlineData(42, "Player", "MRD", "archipelago.gg/room/123", "Enter a server address")]
    public void ValidatesConnectionInputs(int character, string slot, string job, string address, string message)
    {
        using var tracker = new Tracker(new Configuration());
        tracker.Connect(address, slot, "", (ulong)character, job);
        tracker.Update((ulong)character);
        Assert.False(tracker.Active);
        Assert.StartsWith(message, tracker.Status);
        Assert.Equal(0, tracker.StartingCap);
        Assert.Equal("Waiting for slot data", tracker.Blocker(new Check(1, "", "quest", "", 1, "MRD", [], [])));
    }

    [Theory]
    [InlineData("localhost", "ws://localhost:38281")]
    [InlineData("archipelago://127.0.0.1:38282", "ws://127.0.0.1:38282")]
    [InlineData("[::1]", "ws://[::1]:38281")]
    [InlineData("localhost:80", "ws://localhost:80")]
    [InlineData("archipelago.gg:12345", "wss://archipelago.gg:12345")]
    [InlineData("archipelago://example.test", "wss://example.test:38281")]
    [InlineData("ws://example.test:12345", "ws://example.test:12345")]
    [InlineData("example.test/multiworld", "wss://example.test:443")]
    [InlineData("wss://example.test/multiworld", "wss://example.test:443")]
    public void NormalizesHostAndPortAndPreservesExplicitSecureUrls(string address, string endpoint)
    {
        using var tracker = new Tracker(new Configuration());
        tracker.Connect(address, "Player", "", 42);
        Assert.True(tracker.Active);
        var uri = Assert.IsType<Uri>(tracker.ConnectionAddress);
        Assert.Equal(endpoint, $"{uri.Scheme}://{uri.Host}:{uri.Port}");
        Assert.Equal($"Connecting to {uri.Host}:{uri.Port}.", tracker.Status);
    }

    [Fact]
    public async Task GetsPlayerAndGoalProgressFromTheServerWithoutAWebTrackerLink()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker, [], advertisePlayers: true);
        Assert.Null(tracker.TrackerLink);
        var subscriptions = await room.Receive(tracker, "SetNotify");
        var requested = await room.Receive(tracker, "Get");
        var keys = new[] { "_read_client_status_0_1", "_read_client_status_0_2" };
        Assert.Equal(keys, subscriptions.GetProperty("keys").EnumerateArray().Select(key => key.GetString()));
        Assert.Equal(keys, requested.GetProperty("keys").EnumerateArray().Select(key => key.GetString()));
        await room.Send("""[{"cmd":"Retrieved","keys":{"_read_client_status_0_1":20,"_read_client_status_0_2":30}}]""");
        await room.Pump(tracker, () => tracker.RoomPlayers.Any(player => player.GoalReached));
        Assert.Collection(tracker.RoomPlayers,
            player => Assert.Equal(("Marauder", "FFXIV New Character", false), (player.Member.Alias, player.Game, player.GoalReached)),
            player => Assert.Equal(("Miner", "Other Game", true), (player.Member.Alias, player.Game, player.GoalReached)));
        await room.Send("""
            [{"cmd":"RoomUpdate","players":[{"team":0,"slot":1,"alias":"New alias","name":"Player"}]},
             {"cmd":"SetReply","key":"_read_client_status_0_1","value":30}]
            """);
        await room.Pump(tracker, () => tracker.RoomPlayers.Any(player => player.Member.Alias == "New alias" && player.GoalReached));
    }

    [Fact]
    public async Task ResolvesHostedRoomAndLoadsItsWebTrackerAutomaticallyOnLogin()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        await room.Seed(game.Plugin.Tracker, [], viaRoomPage: true);
        Assert.EndsWith($"/ap/tracker/{RoomServer.TrackerId}", game.Plugin.Tracker.TrackerLink);
        Assert.False(game.Plugin.Tracker.CanRequestRoomProgress);
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        while (game.Plugin.RoomTracker.Players.Length == 0)
        {
            game.Tick();
            await Task.Delay(5, timeout.Token);
        }
        Assert.Equal(new PlayerProgress(0, 1, null, "FFXIV New Character", 2, 10, false),
            Assert.Single(game.Plugin.RoomTracker.Players));
    }

    [Fact]
    public async Task DirectConnectionsAutomaticallyRequestAndShowTeamCheckTotals()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker, [], advertisePlayers: true);
        var request = await room.Receive(tracker, "Say");
        Assert.Equal("!status", request.GetProperty("text").GetString());
        Assert.False(tracker.RoomProgressRefreshReady);
        await room.Send("""
            [{"cmd":"RoomUpdate","players":[{"team":0,"slot":1,"alias":"Player","name":"Player"},
              {"team":0,"slot":2,"alias":"Miner has Ore (Second)","name":"Second"},
              {"team":1,"slot":2,"alias":"Miner has Ore (Second)","name":"Second"}]},
             {"cmd":"PrintJSON","type":"CommandResult","data":[{"text":"Player Status on team 0:\nPlayer has 1 connection. (9/90)\n"},
              {"text":"Miner has Ore (Second) has 0 connections and has finished. (23/40)"}]},
             {"cmd":"PrintJSON","type":"Chat","data":[{"text":"Player Status on team 0:\nMiner has Ore (Second) has 1 connection. (0/40)"}]},
             {"cmd":"PrintJSON","type":"CommandResult","data":[{"text":"Player Status on team 1:\nMiner has Ore (Second) has 1 connection. (0/40)"}]},
             {"cmd":"SetReply","key":"_read_client_status_0_1","value":30}]
            """);
        await room.Pump(tracker, () => tracker.GetRoomRows([]).Any(player => player.Name == "Player" && player.GoalReached));
        Assert.Collection(tracker.GetRoomRows([]),
            row => Assert.Equal(new RoomPlayerRow("Player", "FFXIV New Character", 0, 0, 0, true), row),
            row => Assert.Equal(new RoomPlayerRow("Miner has Ore (Second)", "Other Game", 0, 23, 40, true), row),
            row => Assert.Equal(new RoomPlayerRow("Miner has Ore (Second)", "Other Game", 1, null, null, false), row));
    }

    [Fact]
    public async Task RoomTotalsUseTeamAndSlotAndKeepLiveNamesAndStatus()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker, [], advertisePlayers: true);
        await room.Send("""
            [{"cmd":"RoomUpdate","players":[{"team":0,"slot":1,"alias":"Marauder","name":"Player"},
              {"team":0,"slot":2,"alias":"","name":"Miner"},{"team":1,"slot":1,"alias":"","name":"Second team"}]},
             {"cmd":"SetReply","key":"_read_client_status_0_2","value":30}]
            """);
        await room.Pump(tracker, () => tracker.RoomPlayers.Any(player => player.GoalReached));
        var rows = tracker.GetRoomRows([
            new(0, 1, null, "FFXIV New Character", 2, 10, false),
            new(0, 2, "Old alias", "Other Game", 8, 12, false),
            new(1, 1, null, "FFXIV New Character", 3, 10, false)
        ]);
        Assert.Collection(rows,
            row => Assert.Equal(new RoomPlayerRow("Marauder", "FFXIV New Character", 0, 0, 0, false), row),
            row => Assert.Equal(new RoomPlayerRow("Miner", "Other Game", 0, 8, 12, true), row),
            row => Assert.Equal(new RoomPlayerRow("Second team", "FFXIV New Character", 1, 3, 10, false), row));
    }

    [Fact]
    public async Task WritesConnectionStagesAndRefusalOnlyToPluginLogWithoutPassword()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        const string password = "test-private-room-password";
        await room.Connect(tracker, password: password);
        var sent = await room.Receive(tracker, "Connect");
        Assert.Equal(password, sent.GetProperty("password").GetString());
        var version = sent.GetProperty("version");
        Assert.Equal(0, version.GetProperty("major").GetInt32());
        Assert.Equal(6, version.GetProperty("minor").GetInt32());
        Assert.Equal(8, version.GetProperty("build").GetInt32());
        Assert.Equal("Version", version.GetProperty("class").GetString());
        await room.Send("""[{"cmd":"ConnectionRefused","errors":["InvalidSlot","InvalidPassword","IncompatibleVersion"]}]""");
        await room.Pump(tracker, () => !tracker.Active);
        Assert.Empty(game.ChatLines);
        Assert.Collection(game.Logs,
            entry => Assert.StartsWith("Connecting to", entry.Message),
            entry => Assert.StartsWith("WebSocket open", entry.Message),
            entry => Assert.Contains("Signing in", entry.Message),
            entry => Assert.Equal(("Error", tracker.Status), entry));
        Assert.Contains("case-sensitive slot name", tracker.Status);
        Assert.Contains("room password", tracker.Status);
        Assert.Contains("compatibility setting", tracker.Status);
        Assert.All(game.Logs, entry => Assert.DoesNotContain(password, entry.Message));
    }

    [Fact]
    public async Task ExplainsWhyAnHttpRoomPageCannotOpenAWebSocket()
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.ConfigureKestrel(server => server.Listen(IPAddress.Loopback, 0));
        await using var app = builder.Build();
        app.Run(context => context.Response.WriteAsync("Archipelago room page"));
        await app.StartAsync(timeout.Token);
        using var tracker = new Tracker(new Configuration());
        tracker.Connect(new Uri(app.Urls.Single()).Authority, "Player", "", 42);
        while (tracker.Active)
        {
            tracker.Update(42);
            await Task.Delay(5, timeout.Token);
        }
        Assert.Contains("HTTP 200", tracker.Status);
        Assert.Contains("room's Connect address", tracker.Status);
    }

    [Theory]
    [InlineData("""[{"cmd":"RoomInfo","seed_name":"test","password":true}]""", "requires a password")]
    [InlineData("""[{"cmd":"InvalidPacket","type":"arguments","original_cmd":"Connect"}]""", "rejected a protocol packet")]
    public async Task ExplainsRoomPasswordRequirementsAndProtocolRejection(string packet, string explanation)
    {
        using var tracker = new Tracker(new Configuration());
        await using var room = new RoomServer();
        await room.Connect(tracker, sendRoomInfo: false);
        await room.Send(packet);
        await room.Pump(tracker, () => !tracker.Active);
        Assert.Contains(explanation, tracker.Status);
    }

    [Theory]
    [InlineData(2, 42, "MRD", false, "supported FFXIV slot schema")]
    [InlineData(1, 42, "ARC", false, "your character started as ARC")]
    [InlineData(1, 43, "MRD", false, "bound to another FFXIV character")]
    [InlineData(1, 42, "MRD", true, "catalog differs")]
    public async Task RefusesIncompatibleOrWrongCharacterSlots(int schema, int character, string job, bool invalidCatalog,
        string message)
    {
        DalamudFixture.SetConfigSaving();
        var config = new Configuration();
        config.Characters.Add("""["test","0","1"]""", 42);
        using var tracker = new Tracker(config);
        await using var room = new RoomServer();
        await room.Seed(tracker, [], schema: schema, character: (ulong)character, firstClass: job,
            missing: invalidCatalog ? [8] : []);
        Assert.False(tracker.Active);
        Assert.Contains(message, tracker.Status);
    }

    [Fact]
    public async Task ShowsServerRejectionAndKeepsUnacknowledgedChecksAcrossReconnect()
    {
        DalamudFixture.SetConfigSaving();
        var config = new Configuration();
        using var tracker = new Tracker(config);
        var check = new Check(1, "Opening", "quest", "Limsa Lominsa", 1, "MRD", [], []);
        var chained = check with { Id = 2, Checks = [1], AnyChecks = [3], JobTracks = ["CUL", "MRD"] };
        var alternative = check with { Id = 3, Name = "Alternative" };
        await using (var room = new RoomServer())
        {
            await room.Seed(tracker, [check, chained, alternative]);
            Assert.Equal("Needs Opening", tracker.Blocker(chained));
            tracker.Report(check, 42);
            Assert.Equal("Needs one of the preceding checks", tracker.Blocker(chained));
            tracker.Report(alternative, 42);
            Assert.Null(tracker.Blocker(chained));
            tracker.Disconnect();
        }
        await using (var room = new RoomServer())
        {
            await room.Seed(tracker, [check, chained, alternative]);
            Assert.True(tracker.IsPending(1));
            Assert.True(tracker.IsPending(3));
            var replay = await room.Receive(tracker, "LocationChecks");
            Assert.Equal(new long[] { 1, 3 },
                replay.GetProperty("locations").EnumerateArray().Select(id => id.GetInt64()).Order());
            tracker.Update(43);
            Assert.Contains("character bound", tracker.Status);
            await room.Send("""[{"cmd":"ConnectionRefused","errors":["InvalidPassword"]}]""");
            await room.Pump(tracker, () => !tracker.Active);
            Assert.Contains("InvalidPassword. Check the room password", tracker.Status);
        }
    }

    [Fact]
    public async Task ExposesMalformedPacketsAsErrorsAndDropsTheConnection()
    {
        using var tracker = new Tracker(new Configuration());
        await using var room = new RoomServer();
        await room.Connect(tracker);
        await room.Send("""[{"seed_name":"test"}]""");
        await room.Pump(tracker, () => !tracker.Active);
        Assert.StartsWith("Archipelago data error", tracker.Status);
    }

    [Theory]
    [InlineData("SCH", "ACN", true)]
    [InlineData("SMN", "ACN", false)]
    [InlineData("SGE", "SGE", true)]
    public void RoleChecksRespectActualJob(string active, string track, bool expected)
    {
        var check = new Check(1, "Healer finale", "quest", "Radz-at-Han", 90, "ACN", [], [])
        {
            ActiveJobs = ["SCH", "SGE"],
            JobTracks = ["ACN", "SGE"],
        };
        Assert.Equal(expected, check.MatchesJob(active, track));
    }

    [Fact]
    public void LegacySlotsKeepNativeDungeonAndItemIds()
    {
        var boss = new Check(0xFF143C, "Chopper", "boss", "Sastasha", 15, "MRD", [], []);
        Assert.Equal(4u, boss.GameDuty);
        Assert.Equal(4u, boss.GameInstance);
        Assert.Equal(new uint[] { 1204 }, boss.BossEnemies);
        Assert.True((boss with { Id = 0xFF143E }).IsFinalBoss);
        Assert.Equal(4847u, (boss with { Id = 0xFF1407 }).CraftResult);
    }

    [Fact]
    public async Task TrackerAppliesCapsReconcilesChecksAndReportsTheGoal()
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(15));
        var token = timeout.Token;
        var socketReady = new TaskCompletionSource<WebSocket>(TaskCreationOptions.RunContinuationsAsynchronously);
        var finished = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.ConfigureKestrel(server => server.Listen(IPAddress.Loopback, 0));
        await using var app = builder.Build();
        app.UseWebSockets();
        app.Run(async context =>
        {
            using var socket = await context.WebSockets.AcceptWebSocketAsync();
            socketReady.SetResult(socket);
            await finished.Task;
        });
        await app.StartAsync(token);

        DalamudFixture.SetConfigSaving();
            var configuration = new Configuration();
        using var tracker = new Tracker(configuration);
        try
        {
            tracker.Connect(new Uri(app.Urls.Single()).Authority, "Player", "", 42, "MRD");
            Assert.True(tracker.Active, tracker.Status);
            var connection = await socketReady.Task.WaitAsync(token);
            await Send("""[{"cmd":"RoomInfo","seed_name":"test"}]""");
            var dataRequest = await Receive();
            var login = await Receive();
            Assert.Equal("GetDataPackage", dataRequest.GetProperty("cmd").GetString());
            Assert.Equal("Connect", login.GetProperty("cmd").GetString());

            await Send("""
                [{"cmd":"Connected","team":0,"slot":1,"checked_locations":[],"missing_locations":[1,2],"slot_data":{
                    "schema":1,"goal":2,"synced_duties":true,"checks":[
                    {"id":1,"name":"Opening","kind":"quest","zone":"Limsa Lominsa","level":1,"job":"MRD","items":[],"checks":[]},
                    {"id":2,"name":"Finish","kind":"quest","zone":"Gridania","level":50,"job":"BLU","items":[20],"checks":[1]}],
                    "items":{},"cap_item":10,"craft_job_item":11,"job_aliases":{"WAR":"MRD"},
                    "job_cap_rules":{"MRD":{"item":10,"starting_cap":5,"first_unlock_cap":5,"levels_per_item":5},
                                     "BLU":{"item":21,"starting_cap":0,"first_unlock_cap":6,"levels_per_item":5,"maximum_cap":50}}}}]
                """);
            await Pump(() => tracker.CanReport(42));
            Assert.False(tracker.CanReport(43));
            Assert.Equal(5, tracker.JobCap("WAR"));
            Assert.Equal(0, tracker.JobCap("BLU"));
            var opening = tracker.Seed!.Checks[0];
            var goal = tracker.Seed.Checks[1];
            Assert.Equal("Needs Item 20", tracker.Blocker(goal));
            tracker.Report(opening, 43);
            Assert.False(tracker.IsPending(1));
            tracker.Report(opening, 42);
            Assert.True(tracker.IsPending(1));
            Assert.Equal(1, (await Receive()).GetProperty("locations")[0].GetInt64());

            await Send("""[{"cmd":"RoomUpdate","checked_locations":[1]},{"cmd":"ReceivedItems","index":0,"items":[{"item":20},{"item":21}]}]""");
            await Pump(() => tracker.CountItem(21) == 1);
            Assert.False(tracker.IsPending(1));
            Assert.Equal(6, tracker.JobCap("BLU"));
            Assert.Equal("Needs BLU cap 50", tracker.Blocker(goal));

            await Send("""[{"cmd":"ReceivedItems","index":5,"items":[{"item":21}]}]""");
            Assert.Equal("Sync", (await Receive()).GetProperty("cmd").GetString());
            Assert.False(tracker.CanReport(42));
            Assert.Equal(1, tracker.CountItem(21));

            var items = string.Join(",", Enumerable.Repeat("""{"item":21}""", 12));
            await Send($$"""[{"cmd":"ReceivedItems","index":0,"items":[{"item":20},{{items}}]}]""");
            await Pump(() => tracker.CountItem(21) == 12);
            Assert.True(tracker.CanReport(42));
            await Send("""
                [{"cmd":"ReceivedItems","index":12,"items":[{"item":21}]},
                 {"cmd":"DataPackage","data":{"games":{"FFXIV New Character":{"item_name_to_id":{"Blue Mage cap":21}}}}}]
                """);
            await Pump(() => tracker.ItemName(21) == "Blue Mage cap");
            Assert.Equal(12, tracker.CountItem(21));
            Assert.Equal(50, tracker.JobCap("BLU"));
            Assert.Null(tracker.Blocker(goal));
            tracker.Report(goal, 42);
            Assert.Equal(2, (await Receive()).GetProperty("locations")[0].GetInt64());
            await Send("""[{"cmd":"RoomUpdate","checked_locations":[2]}]""");
            var status = await Receive();
            Assert.Equal("StatusUpdate", status.GetProperty("cmd").GetString());
            Assert.Equal(30, status.GetProperty("status").GetInt32());

            async Task Send(string json) =>
                await connection.SendAsync(Encoding.UTF8.GetBytes(json).AsMemory(), WebSocketMessageType.Text, true, token);

            async Task<JsonElement> Receive()
            {
                var buffer = new byte[4096];
                var reading = connection.ReceiveAsync(buffer.AsMemory(), token).AsTask();
                await Pump(() => reading.IsCompleted);
                var result = await reading;
                Assert.True(result.EndOfMessage);
                using var json = JsonDocument.Parse(buffer.AsMemory(0, result.Count));
                return json.RootElement[0].Clone();
            }

            async Task Pump(Func<bool> done)
            {
                while (!done())
                {
                    tracker.Update(42);
                    await Task.Delay(5, token);
                }
            }
        }
        finally
        {
            finished.SetResult();
        }
    }
}
