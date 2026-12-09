using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Numerics;
using System.Threading;
using System.Threading.Tasks;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Textures.TextureWraps;
using Dalamud.Plugin.Services;

namespace ArchipelagoXIVNewChar.Windows;

internal readonly record struct MemePlacement(Vector2 Position, float ViewportFraction)
{
    public static MemePlacement Randomize(Random random) =>
        new(new Vector2(random.NextSingle(), random.NextSingle()), 0.16f + 0.26f * random.NextSingle());

    public (Vector2 TopLeft, Vector2 Size) GetBounds(Vector2 viewportOrigin, Vector2 viewportSize, Vector2 imageSize)
    {
        var margin = viewportSize * 0.02f;
        var available = viewportSize - 2 * margin;
        var limit = available * ViewportFraction;
        var scale = MathF.Min(limit.X / imageSize.X, limit.Y / imageSize.Y);
        var size = imageSize * scale;
        return (viewportOrigin + margin + (available - size) * Position, size);
    }
}

internal sealed class TrapMemeOverlay(ITextureProvider textures, IToastGui toast, IPluginLog log,
    HttpMessageHandler? handler = null) : IDisposable
{
    // See the README for the original posts. Archipelago slot data never supplies URLs.
    internal static readonly IReadOnlyList<string> MemeUrls = Array.AsReadOnly<string>(
    [
        "https://i.imgflip.com/71owl6.jpg",
        "https://i.imgur.com/JNbrYqq.png",
        "https://i.imgur.com/PLqzgcX.jpeg",
        "https://i.imgur.com/pJRjiIH.jpg",
        "https://i.imgur.com/vYNqrxd.jpg",
        "https://i.imgflip.com/646uxo.jpg",
        "https://i.imgflip.com/aynznz.jpg",
        "https://i.imgflip.com/7ijhj9.jpg",
        "https://i.imgflip.com/4rx4ul.jpg",
        "https://i.imgflip.com/2hwj1j.jpg",
        "https://i.imgflip.com/660p94.jpg",
        "https://i.imgflip.com/7ohqn3.jpg",
        "https://i.imgflip.com/7q1c5k.jpg",
        "https://i.imgflip.com/ya5ir.jpg",
        "https://i.imgflip.com/5kvjpp.jpg",
        "https://i.imgur.com/pEHKw34.png",
        "https://i.imgur.com/lEAYn4D.jpg",
        "https://i.imgur.com/eFWaroO.png",
        "https://i.imgur.com/elbuLJt.png",
        "https://i.imgur.com/VQcscqB.png",
        "https://i.imgflip.com/12sjvo.jpg",
        "https://i.imgur.com/RqVdhkv.png",
        "https://i.imgur.com/Iebx8.jpg",
        "https://i.imgur.com/jF5lcjE.jpg",
        "https://i.imgflip.com/355sl.jpg",
        "https://i.imgur.com/yttVsk6.jpg",
    ]);

    private const int MaxImageBytes = 1024 * 1024;
    private static readonly TimeSpan DisplayTime = TimeSpan.FromSeconds(4);
    private readonly Lock overlayState = new();
    private readonly HttpClient http = new(handler ?? new HttpClientHandler
    {
        AllowAutoRedirect = false,
        UseCookies = false,
    });
    private int previousMeme = -1;
    private Task<IDalamudTextureWrap?>? loading;
    private CancellationTokenSource? request;
    private long shownAt;
    private MemePlacement placement;
    private string? fallback;

    public bool IsBusy
    {
        get
        {
            lock (overlayState)
                return loading != null;
        }
    }

    public void Show(string message)
    {
        lock (overlayState)
        {
            var index = Random.Shared.Next(previousMeme < 0 ? MemeUrls.Count : MemeUrls.Count - 1);
            if (previousMeme >= 0 && index >= previousMeme)
                index++;
            previousMeme = index;
            placement = MemePlacement.Randomize(Random.Shared);
            fallback = message;
            request = new CancellationTokenSource(TimeSpan.FromSeconds(5));
            loading = LoadAsync(MemeUrls[index], request.Token);
        }
    }

    public void Draw()
    {
        lock (overlayState)
        {
            if (loading is not { IsCompletedSuccessfully: true } ready)
                return;

            if (ready.Result is not { Width: > 0, Height: > 0 } image)
            {
                if (fallback != null)
                    toast.ShowNormal(fallback);
                Clear();
                return;
            }

            if (shownAt != 0 && Stopwatch.GetElapsedTime(shownAt) >= DisplayTime)
            {
                Clear();
                return;
            }

            var viewport = ImGui.GetMainViewport();
            if (viewport.Size.X <= 0 || viewport.Size.Y <= 0)
                return;
            if (shownAt == 0)
                shownAt = Stopwatch.GetTimestamp();
            var (topLeft, size) = placement.GetBounds(viewport.Pos, viewport.Size, new Vector2(image.Width, image.Height));
            ImGui.GetForegroundDrawList().AddImage(image.Handle, topLeft, topLeft + size);
        }
    }

    private async Task<IDalamudTextureWrap?> LoadAsync(string url, CancellationToken token)
    {
        try
        {
            using var response = await http.GetAsync(url, HttpCompletionOption.ResponseHeadersRead, token)
                .ConfigureAwait(false);
            response.EnsureSuccessStatusCode();
            var content = response.Content;
            if (content.Headers.ContentType?.MediaType is not ("image/jpeg" or "image/png") ||
                content.Headers.ContentLength > MaxImageBytes)
                return null;

            await using var stream = await content.ReadAsStreamAsync(token).ConfigureAwait(false);
            // Read at most one byte past the limit, including when the server omits Content-Length.
            var bytes = new byte[MaxImageBytes + 1];
            var size = await stream.ReadAtLeastAsync(bytes, bytes.Length, throwOnEndOfStream: false, token)
                .ConfigureAwait(false);
            if (size == 0 || size > MaxImageBytes)
                return null;

            return await textures.CreateFromImageAsync(bytes.AsMemory(0, size), "Archipelago trap meme", token)
                .ConfigureAwait(false);
        }
        catch (OperationCanceledException)
        {
            return null;
        }
        catch (Exception exception)
        {
            log.Warning(exception, "Could not load Archipelago trap meme {Url}.", url);
            return null;
        }
    }

    public void Clear()
    {
        lock (overlayState)
        {
            if (loading == null)
                return;

            request?.Cancel();
            request?.Dispose();
            request = null;
            _ = ReleaseAsync(loading);
            loading = null;
            fallback = null;
            shownAt = 0;
        }
    }

    private static async Task ReleaseAsync(Task<IDalamudTextureWrap?> image)
    {
        (await image.ConfigureAwait(false))?.Dispose();
    }

    public void Dispose()
    {
        Clear();
        http.Dispose();
    }
}
