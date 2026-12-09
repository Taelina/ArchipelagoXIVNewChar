using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class WebTrackerTests
{
    [Theory]
    [InlineData("ftp://example.com/tracker/1234567890123456789012")]
    [InlineData("https://user@example.com/tracker/1234567890123456789012")]
    [InlineData("https://example.com/room/1234567890123456789012")]
    public void RejectsUnsupportedTrackerLinks(string link)
    {
        var errors = new List<string>();
        using var tracker = new WebTracker(errors.Add);
        tracker.Update(link);
        Assert.Equal("Enter an Archipelago room tracker link.", tracker.Status);
        Assert.Equal(tracker.Status, Assert.Single(errors));
        Assert.Empty(tracker.Players);
        tracker.Update("");
        Assert.Equal("", tracker.Status);
    }

    [Fact]
    public async Task CombinesCatalogAndProgressByTeamAndSlotAndClearsDataWhenChangingRooms()
    {
        const string id = "abcdefghijklmnopqrstuv";
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        var catalogRequests = 0;
        var progressRequests = 0;
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.ConfigureKestrel(server => server.Listen(IPAddress.Loopback, 0));
        await using var app = builder.Build();
        app.MapGet($"/ap/api/static_tracker/{id}", () =>
        {
            Interlocked.Increment(ref catalogRequests);
            return Results.Content("""
                {"player_locations_total":[{"team":1,"player":1,"total_locations":12},{"team":0,"player":1,"total_locations":5}],
                 "player_game":[{"team":0,"player":1,"game":"FFXIV New Character"}]}
                """, "application/json");
        });
        app.MapGet($"/ap/api/tracker/{id}", () =>
        {
            Interlocked.Increment(ref progressRequests);
            return Results.Content("""
                {"player_checks_done":[{"team":0,"player":1,"locations":[7,12]}],
                 "aliases":[{"team":0,"player":1,"alias":"Marauder"}],
                 "player_status":[{"team":0,"player":1,"status":30}]}
                """, "application/json");
        });
        app.MapGet($"/api/static_tracker/{id}", () => Results.Content("{}", "application/json"));
        app.MapGet($"/api/tracker/{id}", () => Results.Content("{}", "application/json"));
        await app.StartAsync(timeout.Token);
        var origin = app.Urls.Single();
        var errors = new List<string>();
        using var tracker = new WebTracker(errors.Add);

        await Poll($"{origin}/ap/api/tracker/{id}/0/1/?ignored=x#tracker", "Updated at");
        Assert.Collection(tracker.Players,
            player => Assert.Equal(new PlayerProgress(0, 1, "Marauder", "FFXIV New Character", 2, 5, true), player),
            player => Assert.Equal(new PlayerProgress(1, 1, null, "", 0, 12, false), player));
        Assert.Equal(1, Volatile.Read(ref catalogRequests));
        Assert.Equal(1, Volatile.Read(ref progressRequests));

        await Poll($"{origin}/tracker/{id}", "Could not load");
        Assert.Empty(tracker.Players);
        Assert.Contains("JsonException", Assert.Single(errors));

        async Task Poll(string link, string status)
        {
            do
            {
                tracker.Update(link);
                await Task.Delay(5, timeout.Token);
            } while (!tracker.Status.StartsWith(status, StringComparison.Ordinal));
        }
    }
}
