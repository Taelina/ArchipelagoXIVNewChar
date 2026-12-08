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
