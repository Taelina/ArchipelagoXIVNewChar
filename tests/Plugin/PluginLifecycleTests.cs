using System.Net;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class PluginLifecycleTests
{
    [Theory]
    [InlineData(null, "localhost:38281", 0)]
    [InlineData("broken JSON", "localhost:38281", 0)]
    [InlineData("""{"Address":"custom:38281","ValidateLevel":false}""", "custom:38281", 1)]
    public void ReadsLegacySettingsOnlyWhenTheyCanBeDeserialized(string? contents, string address, int saves)
    {
        var directory = Directory.CreateTempSubdirectory("apxiv-config-");
        try
        {
            if (contents != null)
                File.WriteAllText(Path.Combine(directory.FullName, "SamplePlugin.json"), contents);
            using var game = new PluginHarness(configFile: new FileInfo(Path.Combine(directory.FullName, "Current.json")));
            Assert.Equal(address, game.Plugin.Configuration.Address);
            Assert.Equal(saves, game.Saves);
            Assert.Equal(saves == 0, game.Plugin.Configuration.ValidateLevel);
            Assert.Null(Record.Exception(() => game.Raise("OpenMainUi")));
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task PreviewsOfflineAndUsesToastsForRealTrapsWhenImagesAreDisabled()
    {
        using var handler = new TrapResponses();
        using var game = new PluginHarness(handler);
        var tracker = game.Plugin.Tracker;
        game.Tick();
        Assert.True(game.Plugin.CanPreviewTrap);
        game.Plugin.PreviewTrap();
        Assert.False(game.Plugin.CanPreviewTrap);
        game.Tick();
        Assert.Equal(1, handler.Requests);
        game.Raise("Draw");
        Assert.Equal("Archipelago meme trap preview", Assert.Single(game.Toasts));
        Assert.True(game.Plugin.CanPreviewTrap);

        await using var room = new RoomServer();
        await room.Seed(tracker, [], received: [10, 30]);
        game.Config.ShowTrapImages = false;
        game.Tick();
        Assert.Equal("Meme", game.Toasts[1]);
        Assert.Equal("Meme", Assert.Single(game.Warnings));
        Assert.Equal(1, handler.Requests);
        tracker.Disconnect();

        await using var reconnect = new RoomServer();
        await reconnect.Seed(tracker, [], received: [10, 30]);
        Assert.Null(tracker.TakeTrap(42));
        await reconnect.Items(10, 30, 30);
        await reconnect.Pump(tracker, () => tracker.CountItem(30) == 2);
        Assert.Null(tracker.TakeTrap(43));
        Assert.Equal("Meme", tracker.TakeTrap(42));
        Assert.Null(tracker.TakeTrap(42));
    }

    private sealed class TrapResponses : HttpMessageHandler
    {
        public int Requests { get; private set; }

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            Requests++;
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));
        }
    }
}
