using System.Net;
using System.Net.Http.Headers;
using System.Numerics;
using ArchipelagoXIVNewChar.Windows;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Textures.TextureWraps;
using Dalamud.Plugin.Services;
using Xunit;

namespace ArchipelagoXIVNewChar;

public sealed class WindowTests
{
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
             new(4, "Locked", "fate", game.Zone, 1, "MRD", [20], [])], received: [10]);
        game.Plugin.Tracker.Report(game.Plugin.Tracker.Seed!.Checks[0], game.Character);
        Draw(window.Draw);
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
