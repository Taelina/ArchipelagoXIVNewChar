using System;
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

internal sealed class TrapMemeOverlay(ITextureProvider textures, IToastGui toast, IPluginLog log,
    HttpMessageHandler? handler = null) : IDisposable
{
    // See the README for the original posts. Archipelago slot data never supplies URLs.
    private static readonly string[] MemeUrls =
    [
        "https://i.imgflip.com/71owl6.jpg",
        "https://i.imgur.com/JNbrYqq.png",
        "https://i.imgur.com/PLqzgcX.jpeg",
        "https://i.imgur.com/pJRjiIH.jpg",
        "https://i.imgur.com/vYNqrxd.jpg",
    ];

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
            var index = Random.Shared.Next(previousMeme < 0 ? MemeUrls.Length : MemeUrls.Length - 1);
            if (previousMeme >= 0 && index >= previousMeme)
                index++;
            previousMeme = index;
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

            if (shownAt == 0)
                shownAt = Stopwatch.GetTimestamp();
            if (Stopwatch.GetElapsedTime(shownAt) >= DisplayTime)
            {
                Clear();
                return;
            }

            var viewport = ImGui.GetMainViewport();
            var scale = MathF.Min(1, MathF.Min(viewport.Size.X * 0.4f / image.Width,
                                             viewport.Size.Y * 0.32f / image.Height));
            var size = new Vector2(image.Width, image.Height) * scale;
            var topLeft = viewport.Pos + new Vector2((viewport.Size.X - size.X) / 2, viewport.Size.Y * 0.08f);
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
