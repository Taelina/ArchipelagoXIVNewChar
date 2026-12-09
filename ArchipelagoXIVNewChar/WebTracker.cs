using System;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace ArchipelagoXIVNewChar;

internal sealed class WebTracker(Action<string>? logError = null) : IDisposable
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
    private readonly HttpClient http = new(new HttpClientHandler
    {
        AllowAutoRedirect = false,
        UseCookies = false,
    })
    {
        Timeout = TimeSpan.FromSeconds(15),
        MaxResponseContentBufferSize = 32 * 1024 * 1024,
    };

    private string? link;
    private Uri? apiRoot;
    private string? trackerId;
    private DateTime nextPoll;
    private CancellationTokenSource? request;
    private Task<(RoomCatalog Catalog, PlayerProgress[] Players)>? loading;
    private RoomCatalog? catalog;

    public PlayerProgress[] Players { get; private set; } = [];
    public string Status { get; private set; } = "";

    public void Update(string trackerLink)
    {
        if (link != trackerLink)
        {
            Cancel();
            link = trackerLink;
            Players = [];
            catalog = null;
            nextPoll = DateTime.MinValue;
            Status = "";
            (apiRoot, trackerId) = ParseLink(trackerLink);
            if (apiRoot == null && trackerLink.Length != 0)
            {
                Status = "Enter an Archipelago room tracker link.";
                logError?.Invoke(Status);
            }
        }

        if (apiRoot == null || trackerId == null)
            return;

        if (loading is { IsCompleted: true })
        {
            try
            {
                var result = loading.GetAwaiter().GetResult();
                catalog = result.Catalog;
                Players = result.Players;
                Status = $"Updated at {DateTime.Now:t}";
            }
            catch (Exception ex) when (ex is HttpRequestException or JsonException or OperationCanceledException or
                                           InvalidOperationException or NotSupportedException)
            {
                Status = "Could not load the room tracker API. Check the link and host version.";
                var reason = ex is HttpRequestException { StatusCode: { } httpStatus }
                    ? $"HTTP {(int)httpStatus}" : ex.GetType().Name;
                logError?.Invoke($"Archipelago room tracker request failed ({reason}). {Status}");
            }
            finally
            {
                loading = null;
                request?.Dispose();
                request = null;
            }
        }

        if (loading == null && DateTime.UtcNow >= nextPoll)
        {
            nextPoll = DateTime.UtcNow.AddMinutes(1);
            request = new CancellationTokenSource();
            loading = LoadAsync(apiRoot, trackerId, catalog, request.Token);
            if (Players.Length == 0)
                Status = "Loading room tracker…";
        }
    }

    private static (Uri? Root, string? TrackerId) ParseLink(string link)
    {
        if (!Uri.TryCreate(link, UriKind.Absolute, out var uri) || uri.Scheme is not ("https" or "http") ||
            uri.UserInfo.Length != 0)
            return (null, null);

        var match = Regex.Match(uri.AbsolutePath, @"^(?<prefix>/.*?/|/)(?:api/)?tracker/(?<id>[A-Za-z0-9_-]{22})(?:/\d+/\d+)?/?$");
        if (!match.Success)
            return (null, null);
        var prefix = match.Groups["prefix"].Value;
        if (prefix.EndsWith("/api/", StringComparison.Ordinal))
            prefix = prefix[..^4];
        var root = new UriBuilder(uri) { Path = prefix + "api/", Query = "", Fragment = "" }.Uri;
        return (root, match.Groups["id"].Value);
    }

    private async Task<(RoomCatalog, PlayerProgress[])> LoadAsync(
        Uri root, string id, RoomCatalog? cached, CancellationToken token)
    {
        var room = cached ?? await http.GetFromJsonAsync<RoomCatalog>(new Uri(root, $"static_tracker/{id}"),
            JsonOptions, token).ConfigureAwait(false) ?? throw new JsonException("Missing room catalog.");
        var progress = await http.GetFromJsonAsync<RoomProgress>(new Uri(root, $"tracker/{id}"),
            JsonOptions, token).ConfigureAwait(false) ?? throw new JsonException("Missing room data.");
        if (room.PlayerLocationsTotal == null || room.PlayerGame == null || progress.PlayerChecksDone == null)
            throw new JsonException("Incomplete room tracker response.");
        var games = room.PlayerGame.ToLookup(row => (row.Team, row.Player));
        var counts = progress.PlayerChecksDone.ToLookup(row => (row.Team, row.Player));
        var aliases = (progress.Aliases ?? []).ToLookup(row => (row.Team, row.Player));
        var statuses = (progress.PlayerStatus ?? []).ToLookup(row => (row.Team, row.Player));
        var players = room.PlayerLocationsTotal.OrderBy(row => row.Team).ThenBy(row => row.Player).Select(row =>
        {
            var key = (row.Team, row.Player);
            return new PlayerProgress(row.Team, row.Player, aliases[key].FirstOrDefault()?.Alias,
                games[key].FirstOrDefault()?.Game ?? "", counts[key].FirstOrDefault()?.Locations?.Length ?? 0,
                row.TotalLocations, statuses[key].FirstOrDefault()?.Status == 30);
        }).ToArray();
        return (room, players);
    }

    private void Cancel()
    {
        request?.Cancel();
        request?.Dispose();
        request = null;
        if (loading != null)
            _ = loading.ContinueWith(task => _ = task.Exception, TaskContinuationOptions.OnlyOnFaulted);
        loading = null;
    }

    public void Dispose()
    {
        Cancel();
        http.Dispose();
    }

    private sealed record SlotTotal(int Team, int Player, int TotalLocations);
    private sealed record SlotGame(int Team, int Player, string Game);
    private sealed record SlotChecks(int Team, int Player, long[] Locations);
    private sealed record SlotAlias(int Team, int Player, string? Alias);
    private sealed record SlotStatus(int Team, int Player, int Status);
    private sealed record RoomCatalog(SlotTotal[] PlayerLocationsTotal, SlotGame[] PlayerGame);
    private sealed record RoomProgress(SlotChecks[] PlayerChecksDone, SlotAlias[]? Aliases, SlotStatus[]? PlayerStatus);
}

internal sealed record PlayerProgress(int Team, int Player, string? Alias, string Game, int Checked, int Total,
    bool GoalReached);
