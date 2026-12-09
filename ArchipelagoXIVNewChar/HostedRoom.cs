using System;
using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace ArchipelagoXIVNewChar;

internal sealed record HostedRoom(Uri Page, string Prefix, string Id)
{
    private static readonly HttpClient Http = new(new HttpClientHandler
    {
        AllowAutoRedirect = false,
        UseCookies = false,
    })
    {
        Timeout = TimeSpan.FromSeconds(15),
        MaxResponseContentBufferSize = 1024 * 1024,
    };

    private static readonly Regex RoomPath = new(@"^(?<prefix>/.*?/|/)room/(?<id>[A-Za-z0-9_-]{22})/?$");
    private static readonly Regex TrackerId = new(@"\A[A-Za-z0-9_-]{22}\z");

    public static HostedRoom? FromPage(Uri page)
    {
        if (page.Scheme is not ("http" or "https"))
            return null;
        var match = RoomPath.Match(page.AbsolutePath);
        return match.Success ? new HostedRoom(page, match.Groups["prefix"].Value, match.Groups["id"].Value) : null;
    }

    public async Task<(Uri Socket, string? TrackerLink)> ResolveAsync(CancellationToken token)
    {
        try
        {
            var statusUri = new Uri(Page, $"{Prefix}api/room_status/{Id}");
            var status = await Http.GetFromJsonAsync<JsonElement>(statusUri, token).ConfigureAwait(false);
            if (!status.TryGetProperty("last_port", out var value) || value.ValueKind != JsonValueKind.Number ||
                !value.TryGetInt32(out var port) || port is < 1 or > 65535)
                throw new IOException("The hosted room has no active server port. Open its room page and try again.");

            var socket = new UriBuilder(Page.IsLoopback && Page.Scheme == "http" ? "ws" : "wss", Page.Host, port).Uri;
            string? trackerLink = null;
            if (status.TryGetProperty("tracker", out var tracker) && tracker.ValueKind == JsonValueKind.String &&
                tracker.GetString() is { } id && TrackerId.IsMatch(id))
                trackerLink = new Uri(Page, $"{Prefix}tracker/{id}").AbsoluteUri;
            return (socket, trackerLink);
        }
        catch (OperationCanceledException) when (!token.IsCancellationRequested)
        {
            throw new TimeoutException("Timed out looking up the hosted room. Check its address and try again.");
        }
        catch (HttpRequestException ex)
        {
            var reason = ex.StatusCode is { } status ? $"HTTP {(int)status}" : ex.HttpRequestError.ToString();
            throw new IOException($"Could not look up the hosted room ({reason}). Check its room page link.");
        }
        catch (Exception ex) when (ex is JsonException or InvalidOperationException or NotSupportedException)
        {
            throw new IOException("The hosted room returned invalid status data. Check its room page link.");
        }
    }
}
