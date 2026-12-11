using System.Net;
using System.Net.Http.Headers;
using System.Numerics;
using System.Reflection;
using ArchipelagoXIVNewChar.Windows;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Textures.TextureWraps;
using Dalamud.Plugin.Services;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class WindowTests
{
    [Fact]
    public async Task GameNamesLocalizeTrackerAndServerBarWhileChecksKeepTheirOriginalKeys()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.Zone = "Gridania";
        tracker.DisplayNames = new GameNames((kind, id) => (kind, id) switch
        {
            (GameNameKind.Quest, 300) => ("Opening", "Ouverture"),
            (GameNameKind.Aetheryte, 10) => ("Bentbranch Meadows", "Ranch de Brancharquée"),
            (GameNameKind.Item, 4847) => ("Table Salt", "Sel de table"),
            _ => (null, null),
        }, name => name == "Gridania" ? "Gridania localisée" : null);
        await room.Seed(tracker,
            [new(1, "Opening (300)", "quest", "Gridania", 1, "MRD", [], [], QuestId: 300),
             new(2, "Bentbranch Meadows Aetheryte", "attunement", "Gridania", 1, "MRD", [], [], AetheryteId: 10),
             new(3, "Unknown quest", "quest", "Gridania", 1, "MRD", [], [], QuestId: 301)],
            received: [20]);
        var checks = RenderText(() => new MainWindow(game.Plugin).DrawChecks(tracker.Seed!));
        Assert.Contains("Ouverture (300)", checks);
        Assert.Contains("Gridania localisée", checks);
        Assert.Contains("Ranch de Brancharquée", checks);
        Assert.Contains("Unknown quest", checks);
        game.Scan();
        Assert.Contains("Ouverture (300)", game.ServerBarTooltip!.TextValue);
        Assert.Null(game.Plugin.ReportBlocker(tracker.Seed!.Checks[0]));
        Assert.Equal("Gridania", tracker.Seed.Checks[0].Zone);
        Assert.Equal("Gridania localisée", tracker.ItemName(20));
        Assert.Equal("Craft Sel de table", tracker.LocationName(
            new Check(0xFF1407, "Craft Table Salt", "craft", "Gridania", 1, "CUL", [], [])));
    }

    [Fact]
    public void TrapPoolContainsAtLeastTwentyDistinctDirectImages()
    {
        var urls = TrapMemeOverlay.MemeUrls;
        Assert.True(urls.Count >= 20);
        Assert.Equal(urls.Count, urls.Distinct(StringComparer.Ordinal).Count());
        Assert.All(urls, url =>
        {
            var uri = new Uri(url);
            Assert.Equal(Uri.UriSchemeHttps, uri.Scheme);
            Assert.Matches(@"\.(png|jpe?g)$", uri.AbsolutePath);
        });
    }

    [Theory]
    [InlineData(1920, 1080, 420, 1000)]
    [InlineData(2560, 1080, 1000, 420)]
    [InlineData(800, 1200, 360, 360)]
    public void TrapPlacementVariesAndStaysInsideTheViewport(int width, int height, int imageWidth, int imageHeight)
    {
        var viewportOrigin = new Vector2(-60, 120);
        var viewportSize = new Vector2(width, height);
        var imageSize = new Vector2(imageWidth, imageHeight);
        var random = new Random(42);
        var bounds = Enumerable.Range(0, 40).Select(_ => MemePlacement.Randomize(random)
            .GetBounds(viewportOrigin, viewportSize, imageSize)).ToArray();

        Assert.True(bounds.Select(bound => bound.TopLeft).Distinct().Count() > 1);
        Assert.True(bounds.Select(bound => bound.Size).Distinct().Count() > 1);
        Assert.All(bounds, bound =>
        {
            var bottomRight = bound.TopLeft + bound.Size;
            Assert.InRange(bound.TopLeft.X, viewportOrigin.X, viewportOrigin.X + width);
            Assert.InRange(bound.TopLeft.Y, viewportOrigin.Y, viewportOrigin.Y + height);
            Assert.InRange(bottomRight.X, bound.TopLeft.X, viewportOrigin.X + width);
            Assert.InRange(bottomRight.Y, bound.TopLeft.Y, viewportOrigin.Y + height);
            Assert.Equal(imageSize.X / imageSize.Y, bound.Size.X / bound.Size.Y, 5);
        });
    }

    [Fact]
    public void PlacementStaysFixedForTheSameTrap()
    {
        var placement = MemePlacement.Randomize(new Random(5));
        var viewportSize = new Vector2(1920, 1080);
        var imageSize = new Vector2(640, 480);
        var firstFrame = placement.GetBounds(Vector2.Zero, viewportSize, imageSize);
        Assert.Equal(firstFrame, placement.GetBounds(Vector2.Zero, viewportSize, imageSize));
    }

    [Fact]
    public async Task CompactTrackerShowsStatusAndOnlyDoableChecks()
    {
        using var game = new PluginHarness();
        var window = new MainWindow(game.Plugin);
        var offline = RenderText(window.DrawCompact);
        Assert.Contains("Disconnected", offline);
        Assert.Contains("Logic unavailable", offline);

        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        await room.Seed(tracker,
            [new(1, "Available quest", "quest", game.Zone, 1, "MRD", [], [], QuestId: 301),
             new(2, "Locked quest", "quest", game.Zone, 1, "MRD", [20], [], QuestId: 302),
             new(3, "Finished quest", "quest", game.Zone, 1, "MRD", [], [], QuestId: 303)]);
        tracker.Report(tracker.Seed!.Checks[2], game.Character);
        game.Scan();
        var online = RenderText(window.DrawCompact);
        Assert.Contains("Connected", online);
        Assert.Contains("In logic", online);
        Assert.Contains("Available quest", online);
        Assert.DoesNotContain("Locked quest", online);
        Assert.DoesNotContain("Finished quest", online);
        Assert.DoesNotContain("Players", online);

        game.Level = 6;
        game.Scan();
        Assert.Contains("Out of logic", RenderText(window.DrawCompact));
    }

    [Fact]
    public async Task TrackerWindowDrawsOfflineAndWithASeed()
    {
        using var game = new PluginHarness();
        var window = new MainWindow(game.Plugin);
        Draw(window.Draw);
        await using var room = new RoomServer();
        await room.Seed(game.Plugin.Tracker,
            [new(1, "Opening", "quest", game.Zone, 1, "MRD", [], []),
             new(2, "Sastasha", "boss", "Sastasha", 1, "MRD", [], []),
             new(3, "Unknown type", "unknown", game.Zone, 1, "MRD", [], []),
             new(4, "Locked", "fate", game.Zone, 1, "MRD", [20], [])], received: [10, 30, 0xFF1404], advertisePlayers: true);
        game.Plugin.Tracker.Report(game.Plugin.Tracker.Seed!.Checks[0], game.Character);
        var checks = RenderText(window.Draw);
        Assert.Contains("Sastasha", checks);
        Assert.DoesNotContain("Test meme trap", checks);

        var unlocks = RenderText(() => window.DrawUnlocks(game.Plugin.Tracker.Seed!));
        Assert.Contains("Marauder cap", unlocks);
        Assert.DoesNotContain("Meme trap", unlocks);
        Assert.DoesNotContain("Sailor's Token", unlocks);

        var players = RenderText(window.DrawRoom);
        Assert.Contains("Marauder", players);
        Assert.Contains("Miner", players);
        Assert.DoesNotContain("Group", players);
        Assert.Contains("0 / 4", players);
        Assert.Contains("Test meme trap", RenderText(window.DrawSettings));
    }

    [Fact]
    public async Task RoomTabKeepsServerPlayerNamesAndShowsLiveProgressWithPartialWebData()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        var window = new MainWindow(game.Plugin);
        await room.Seed(tracker,
            [new(7, "Opening", "quest", game.Zone, 1, "MRD", [], [], QuestId: 300),
             new(12, "Sastasha", "boss", "Sastasha", 1, "MRD", [], [])],
            viaRoomPage: true, advertisePlayers: true);
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        while (game.Plugin.RoomTracker.Players.Length == 0)
        {
            game.Tick();
            await Task.Delay(5, timeout.Token);
        }

        await room.Send("""[{"cmd":"RoomUpdate","checked_locations":[7]},{"cmd":"SetReply","key":"_read_client_status_0_2","value":30}]""");
        await room.Pump(tracker, () => tracker.IsChecked(7) && tracker.RoomPlayers.Any(player => player.GoalReached));
        var players = RenderText(window.DrawRoom);
        Assert.Contains("Marauder", players);
        Assert.Contains("Miner", players);
        Assert.Contains("1 / 2", players);
        Assert.Contains("Goal reached", players);
        Assert.DoesNotContain("Slot 1", players);
    }

    [Theory]
    [InlineData("wss://example.test:12345", "example.test:12345", "wss", 12345)]
    [InlineData("WSS://example.test", "example.test", "wss", 443)]
    [InlineData("wss://127.0.0.1:19000", "127.0.0.1:19000", "wss", 19000)]
    [InlineData("ws://example.test:12345", "ws://example.test:12345", "ws", 12345)]
    public void HidesTheSecurePrefixWithoutChangingTheConnection(string address, string display, string scheme, int port)
    {
        using var tracker = new Tracker(new Configuration());
        Assert.Equal(display, Tracker.DisplayAddress(address));
        tracker.Connect(address, "Player", "", 42);
        var actualAddress = Assert.IsType<Uri>(tracker.ConnectionAddress);
        Assert.Equal(scheme, actualAddress.Scheme);
        Assert.Equal(port, actualAddress.Port);
        Assert.DoesNotContain("wss://", tracker.Status);
    }

    [Fact]
    public async Task OffersChecksAcrossUnlockedAreasAndDuties()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        var zone = game.Zone;
        game.UnlockedJobLevels[3] = 5;
        await room.Seed(tracker,
            [new(1, "Ready", "quest", zone, 1, "MRD", [], []),
             new(2, "Waiting for item", "quest", zone, 1, "MRD", [20], []),
             new(3, "Other job", "craft", zone, 1, "CUL", [], []),
             new(4, "Locked zone", "attunement", "Gridania", 1, "MRD", [], []),
             new(5, "Higher level", "quest", zone, 6, "MRD", [], []),
             new(6, "Unsupported", "unknown", zone, 1, "MRD", [], []),
             new(7, "FATE hook unavailable", "fate", zone, 1, "MRD", [], []),
             new(8, "Sastasha", "boss", "Sastasha", 1, "MRD", [21], [], DutyId: 4),
             new(9, "Remote zone", "quest", "Middle La Noscea", 1, "MRD", [], []),
             new Check(10, "Culinarian quest", "quest", zone, 1, "CUL", [], []) { ActiveJobs = ["CUL"] }],
            received: [11]);
        Assert.Equal(new long[] { 1, 3, 9, 10 }, game.Plugin.DoableChecks().Select(entry => entry.Check.Id));
        tracker.Report(tracker.Seed!.Checks[0], game.Character);
        Assert.Equal(new long[] { 3, 9, 10 }, game.Plugin.DoableChecks().Select(entry => entry.Check.Id));
        await room.Items(11, 20, 21);
        await room.Pump(tracker, () => tracker.HasItem(21));
        Assert.Equal(new long[] { 2, 3, 4, 8, 9, 10 }, game.Plugin.DoableChecks().Select(entry => entry.Check.Id));
        var boss = tracker.Seed.Checks.Single(check => check.Id == 8);
        Assert.Equal("Report from Sastasha.", game.Plugin.ReportBlocker(boss));
        game.Level = 6;
        Assert.Equal(new long[] { 3, 10 }, game.Plugin.DoableChecks().Select(entry => entry.Check.Id));
        game.Config.ValidateLevel = false;
        Assert.Equal(new long[] { 2, 3, 4, 8, 9, 10 }, game.Plugin.DoableChecks().Select(entry => entry.Check.Id));
        game.Character = 43;
        Assert.Empty(game.Plugin.DoableChecks());
    }

    [Fact]
    public async Task LabelsOnlyJobsThatMeetNativeUnlockSeedUnlockAndLevelRequirements()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.UnlockedJobLevels[1] = 5;
        game.UnlockedJobLevels[3] = 2;
        game.UnlockedJobLevels[5] = 15;
        await room.Seed(tracker,
            [new Check(1, "Shared MSQ", "quest", game.Zone, 5, "MRD", [], []) { JobTracks = ["MRD", "GLA"] },
             new Check(2, "Higher duty", "boss", "Sastasha", 10, "MRD", [], [], DutyId: 4) { JobTracks = ["MRD", "GLA"] },
             new Check(3, "Paladin quest", "quest", game.Zone, 1, "GLA", [], []) { ActiveJobs = ["PLD"] },
             new Check(4, "Craft", "craft", game.Zone, 3, "CUL", [], [])],
            received: [11], allowedJobs: ["MRD", "GLA", "PLD", "CUL"],
            jobCapItems: new() { ["MRD"] = 10, ["GLA"] = 50, ["CUL"] = 11 });

        var onlyMarauder = Assert.Single(game.Plugin.DoableChecks());
        Assert.Equal(1, onlyMarauder.Check.Id);
        Assert.Equal(["MRD"], onlyMarauder.Jobs);
        await room.Items(11, 50);
        await room.Pump(tracker, () => tracker.JobCap("GLA") == 5);
        Assert.Equal(["MRD"], Assert.Single(game.Plugin.DoableChecks()).Jobs);
        game.Config.ValidateLevel = false;
        Assert.Equal(["GLA", "MRD"], Assert.Single(game.Plugin.DoableChecks()).Jobs);
        await room.Items(11, 50, 50, 50);
        await room.Pump(tracker, () => tracker.JobCap("GLA") == 15);
        Assert.Equal(["GLA"], game.Plugin.DoableChecks().Single(entry => entry.Check.Id == 2).Jobs);
        Assert.DoesNotContain(game.Plugin.DoableChecks(), entry => entry.Check.Id == 3);

        game.UnlockedJobLevels[6] = 15;
        Assert.Equal(["PLD"], game.Plugin.DoableChecks().Single(entry => entry.Check.Id == 3).Jobs);
        game.UnlockedJobLevels[3] = 5;
        game.Job = 3;
        var window = new MainWindow(game.Plugin);
        var labels = RenderText(() => window.DrawChecks(tracker.Seed!));
        Assert.Contains("Jobs", labels);
        Assert.Contains("GLA / MRD", labels);
        Assert.Contains("CUL", game.Plugin.DoableChecks().Single(entry => entry.Check.Id == 4).Jobs);
    }

    [Fact]
    public async Task CheckFiltersCombineAndCurrentJobFollowsJobChanges()
    {
        using var game = new PluginHarness();
        await using var room = new RoomServer();
        var tracker = game.Plugin.Tracker;
        game.UnlockedJobLevels[1] = 5;
        game.UnlockedJobLevels[3] = 5;
        await room.Seed(tracker,
            [new(1, "Opening", "quest", game.Zone, 1, "MRD", [], []),
             new(2, "Table Salt", "craft", game.Zone, 1, "CUL", [], [])], received: [11]);
        var window = new MainWindow(game.Plugin);
        string Render() => RenderText(() => window.DrawChecks(tracker.Seed!));
        void Set(string field, object? value) =>
            typeof(MainWindow).GetField(field, BindingFlags.Instance | BindingFlags.NonPublic)!.SetValue(window, value);

        var initial = Render();
        Assert.Contains("All jobs", initial);
        Assert.Contains("All categories", initial);
        Assert.Contains("Current job", initial);
        Assert.Contains("Opening", initial);
        Assert.Contains("Table Salt", initial);

        Set("checkJobFilter", "CUL");
        Assert.DoesNotContain("Opening", Render());
        Assert.Contains("Table Salt", Render());
        Set("checkCategoryFilter", "MSQ");
        Assert.Contains("No available checks match your filters", Render());

        Set("currentJobOnly", true);
        Assert.Contains("Opening", Render());
        Assert.DoesNotContain("Table Salt", Render());
        game.Job = 3;
        Assert.Contains("No available checks match your filters", Render());
        Set("checkCategoryFilter", null);
        Assert.Contains("Table Salt", Render());
        Set("currentJobOnly", false);
        Assert.DoesNotContain("Opening", Render());
        Assert.Contains("Table Salt", Render());
    }

    [Theory]
    [InlineData("image/jpeg", 2, true)]
    [InlineData("image/png", 0, false)]
    [InlineData("text/html", 2, false)]
    [InlineData("image/png", 1024 * 1024 + 1, false)]
    public void OverlayDisplaysAValidImageOrFallsBackToToast(string mediaType, int length, bool valid)
    {
        var toasts = new List<string>();
        var released = 0;
        var texture = DalamudProxy.Create<IDalamudTextureWrap>((method, _) => method.Name switch
        {
            "get_Width" or "get_Height" => 16,
            "get_Handle" => default(ImTextureID),
            "Dispose" => Interlocked.Increment(ref released),
            _ => throw new NotSupportedException(method.Name),
        });
        var textures = DalamudProxy.Create<ITextureProvider>((method, args) =>
        {
            Assert.Equal("CreateFromImageAsync", method.Name);
            Assert.Equal(length, ((ReadOnlyMemory<byte>)args[0]!).Length);
            return Task.FromResult(texture);
        });
        var toast = DalamudProxy.Create<IToastGui>((_, args) =>
        {
            toasts.Add((string)args[0]!);
            return null;
        });
        var log = DalamudProxy.Create<IPluginLog>((_, _) => null);
        using var handler = new StaticResponse(_ =>
        {
            var content = new ByteArrayContent(new byte[length]);
            content.Headers.ContentType = new MediaTypeHeaderValue(mediaType);
            return new HttpResponseMessage(HttpStatusCode.OK) { Content = content };
        });
        using var overlay = new TrapMemeOverlay(textures, toast, log, handler);
        overlay.Draw();
        overlay.Show("Trap message");
        Assert.True(overlay.IsBusy);
        if (valid)
        {
            Draw(overlay.Draw);
            Assert.True(overlay.IsBusy);
            Assert.Empty(toasts);
            overlay.Clear();
            Assert.Equal(1, released);
        }
        else
        {
            overlay.Draw();
            Assert.Equal("Trap message", Assert.Single(toasts));
        }
        Assert.False(overlay.IsBusy);
    }

    private static string RenderText(Action draw)
    {
        var path = Path.GetTempFileName();
        try
        {
            Draw(() =>
            {
                ImGui.LogToFile(0, path);
                draw();
                ImGui.LogFinish();
            });
            return File.ReadAllText(path);
        }
        finally
        {
            File.Delete(path);
        }
    }

    private static unsafe void Draw(Action draw)
    {
        var context = ImGui.CreateContext();
        try
        {
            var io = ImGui.GetIO();
            io.DisplaySize = new Vector2(1024, 768);
            byte* pixels;
            int width, height;
            io.Fonts.GetTexDataAsRGBA32(0, &pixels, &width, &height);
            ImGui.NewFrame();
            ImGui.SetNextWindowSize(new Vector2(640, 480), ImGuiCond.Always);
            ImGui.Begin("Tracker test");
            draw();
            ImGui.End();
            ImGui.Render();
            Assert.True(ImGui.GetDrawData().Valid);
        }
        finally
        {
            ImGui.DestroyContext(context);
        }
    }

    private sealed class StaticResponse(Func<HttpRequestMessage, HttpResponseMessage> respond) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token) =>
            Task.FromResult(respond(request));
    }
}
