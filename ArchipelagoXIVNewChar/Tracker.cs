using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.WebSockets;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace ArchipelagoXIVNewChar;

internal sealed record Check(long Id, string Name, string Kind, string Zone, int Level, string Job,
    long[] Items, long[] Checks, uint ItemId = 0, uint DutyId = 0, uint[]? Enemies = null,
    uint EncounterObject = 0, bool FinalBoss = false, uint InstanceId = 0, uint QuestId = 0, uint SuccessorEnemy = 0, uint[]? QuestAliases = null, long[]? AnyChecks = null, uint AetheryteId = 0, uint TerritoryId = 0)
{
    public bool DutyClearProvesBoss { get; init; }
    public bool Spearfishing { get; init; }
    public string[]? ActiveJobs { get; init; }
    public string[]? JobTracks { get; init; }

    public string JobLabel => ActiveJobs is { Length: > 0 } jobs ? string.Join(" / ", jobs) : Job;
    public bool MatchesJob(string activeJob, string track) =>
        ActiveJobs is { Length: > 0 } jobs ? jobs.Contains(activeJob)
        : JobTracks is { Length: > 0 } tracks ? tracks.Contains(track)
        : Job == track;

    // Schema 1 rooms created before game data was shipped in slot data.
    public uint CraftResult => ItemId != 0 ? ItemId : Id == 0xFF1407 ? 4847u : 0;
    public uint GameDuty => DutyId != 0 ? DutyId : Id is 0xFF1408 or 0xFF143C or 0xFF143D or 0xFF143E ? 4u : 0;
    public uint GameInstance => InstanceId != 0 ? InstanceId : GameDuty;
    public uint[] BossEnemies => Enemies ?? (Id == 0xFF143C ? [1204u] : []);
    public uint BossResultObject => EncounterObject != 0 ? EncounterObject : Id == 0xFF143D ? 2000255u : 0;
    public bool IsFinalBoss => FinalBoss || Id == 0xFF143E;
}

internal sealed record Seed(int Schema, long Goal, bool SyncedDuties, Check[] Checks,
    Dictionary<long, string> Items, long CapItem, long CraftJobItem, Dictionary<string, long>? Regions = null, Dictionary<string, long>? JobCapItems = null,
    Dictionary<string, string>? JobAliases = null, string StartingClass = "MRD",
    string[]? StartingRegions = null)
{
    public Dictionary<long, string>? TrapMessages { get; init; }
    public Dictionary<string, JobCapRule>? JobCapRules { get; init; }
    public string[]? AllowedJobs { get; init; }
}

internal sealed record JobCapRule(long Item, int StartingCap, int FirstUnlockCap, int LevelsPerItem = 5)
{
    public int? MaximumCap { get; init; }
}

internal sealed record RoomMember(int Team, int Slot, string Alias, string Name);
internal sealed record RoomSlot(string Game, int Type)
{
    public string? Name { get; init; }
}
internal sealed record RoomPlayerRow(string Name, string Game, int Team, int? Checked, int? Total, bool GoalReached);
internal sealed record RoomCheckTotal(int Checked, int Total, bool GoalReached);

internal sealed record ItemChatMessage(string Player, string Action, string Item, string? Other = null,
    bool IsLevelCap = false);

internal sealed class Tracker(Configuration configuration, Action<string, bool>? log = null,
    Action<ItemChatMessage>? announceItem = null) : IDisposable
{
    private const string Game = "FFXIV New Character";
    private const long LegacyFillerItemId = 0xFF1404;
    private static readonly Regex RoomStatusLine = new(
        @"^(?<name>.+) has [0-9]+ connections?(?: and (?<state>has finished|is ready))?\. \((?<checks>[0-9]+)/(?<total>[0-9]+)\)$");
    // Older slots only supplied the aliases present in their quest catalog.
    private static readonly Dictionary<string, string> BaseClassByUpgrade = new()
    {
        ["PLD"] = "GLA", ["MNK"] = "PGL", ["WAR"] = "MRD", ["DRG"] = "LNC", ["BRD"] = "ARC",
        ["WHM"] = "CNJ", ["BLM"] = "THM", ["SMN"] = "ACN", ["SCH"] = "ACN", ["NIN"] = "ROG",
    };
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
    };

    private ArchipelagoConnection? connection;
    private readonly List<long> received = new();
    private readonly Dictionary<long, int> itemCounts = new();
    private readonly Dictionary<string, string> jobFamilyLabels = new();
    private readonly HashSet<long> checkedLocations = new();
    private readonly HashSet<long> sentChecks = new();
    private HashSet<long> pending = new();
    private Dictionary<long, string> itemNames = new();
    private Dictionary<long, string> locationNames = new();
    private Dictionary<long, Check> checksById = new();
    private Dictionary<string, uint> dutiesByName = new();
    private Dictionary<long, string> regionsByItem = new();
    private string? roomSeed;
    private string? roomSlotKey;
    private int trapCursor;
    private string slot = "";
    private string password = "";
    private ulong connectingCharacter;
    private string? connectingClass;
    private ulong boundCharacter;
    private bool syncing;
    private bool goalSent;
    private DateTime? responseDeadline;
    private RoomMember[] roomMembers = [];
    private Dictionary<int, RoomSlot> roomSlots = new();
    private readonly Dictionary<string, int> roomStatuses = new();
    private readonly Dictionary<int, RoomCheckTotal> roomCheckTotals = new();
    private DateTime nextRoomProgressRequest;
    private readonly Dictionary<string, Dictionary<long, string>> otherItemNames = new();
    private readonly Dictionary<string, List<(long Item, int Sender, int Recipient)>> pendingSends = new();
    private int connectedTeam;
    private int connectedSlot;

    public Seed? Seed { get; private set; }
    internal GameNames? DisplayNames { get; set; }
    public string Status { get; private set; } = "Disconnected";
    public bool Active => connection != null;
    public Uri? ConnectionAddress => connection?.Address;
    public string? TrackerLink => Seed == null ? null : connection?.TrackerLink;
    public bool CanRequestRoomProgress => Active && Seed != null && TrackerLink == null &&
        roomMembers.Any(member => member.Team == connectedTeam && member.Slot != connectedSlot);
    public bool RoomProgressRefreshReady => DateTime.UtcNow >= nextRoomProgressRequest;
    public IEnumerable<(RoomMember Member, string Game, bool GoalReached)> RoomPlayers =>
        roomMembers.Select(member => (member, roomSlots.GetValueOrDefault(member.Slot)?.Game ?? "",
            roomStatuses.GetValueOrDefault(StatusKey(member)) == 30));
    public string StartingClass => Seed?.StartingClass ?? "MRD";
    public int StartingCap => JobCap(StartingClass);

    public IEnumerable<RoomPlayerRow> GetRoomRows(IEnumerable<PlayerProgress> webPlayers)
    {
        var web = webPlayers.ToLookup(player => (player.Team, player.Player));
        var roster = RoomPlayers.ToDictionary(player => (player.Member.Team, player.Member.Slot));
        if (roster.Count == 0)
        {
            foreach (var group in web)
            {
                var player = group.First();
                if (roomSlots.GetValueOrDefault(player.Player) is null or { Type: 1 })
                {
                    var member = new RoomMember(player.Team, player.Player, player.Alias ?? "", "");
                    roster.Add((member.Team, member.Slot), (member, player.Game, player.GoalReached));
                }
            }
        }

        var seed = Seed;
        if (seed != null)
        {
            var local = new RoomMember(connectedTeam, connectedSlot, "", PlayerName(connectedSlot));
            roster.TryAdd((local.Team, local.Slot), (local, Game, false));
        }

        foreach (var ((team, slotId), (member, game, goalReached)) in roster.OrderBy(entry => entry.Key))
        {
            var progress = web[(team, slotId)].FirstOrDefault();
            var totals = team == connectedTeam ? roomCheckTotals.GetValueOrDefault(slotId) : null;
            var local = seed != null && team == connectedTeam && slotId == connectedSlot;
            var name = !string.IsNullOrWhiteSpace(member.Alias) ? member.Alias
                : !string.IsNullOrWhiteSpace(member.Name) ? member.Name
                : local ? PlayerName(slotId) : $"Slot {slotId}";
            var reached = roomStatuses.TryGetValue(StatusKey(member), out var status)
                ? status == 30
                : goalReached || totals?.GoalReached == true || progress?.GoalReached == true;
            yield return new RoomPlayerRow(name, game.Length > 0 ? game : progress?.Game ?? "", team,
                local ? checkedLocations.Count : totals?.Checked ?? progress?.Checked,
                local ? seed!.Checks.Length : totals?.Total ?? progress?.Total, reached);
        }
    }

    public void RequestRoomProgress()
    {
        // MultiServer broadcasts the command in chat, so only join and explicit refresh send it.
        if (CanRequestRoomProgress && RoomProgressRefreshReady &&
            connection!.Send(new { cmd = "Say", text = "!status" }))
            nextRoomProgressRequest = DateTime.UtcNow.AddSeconds(15);
    }

    public bool IsJobAllowed(string job) => Seed?.AllowedJobs?.Contains(job) ?? true;

    public string JobTrack(string job) => IsJobAllowed(job)
        ? Seed?.JobAliases?.GetValueOrDefault(job)
          ?? (HasJobTrack(job) ? job : BaseClassByUpgrade.GetValueOrDefault(job, job))
        : job;

    public bool HasJobTrack(string job) => Seed is { } seed && (job == seed.StartingClass ||
        seed.JobCapRules?.ContainsKey(job) == true || seed.JobCapItems?.ContainsKey(job) == true);

    public string JobFamilyLabel(string job)
    {
        var track = JobTrack(job);
        if (jobFamilyLabels.TryGetValue(track, out var label))
            return label;

        var upgrades = BaseClassByUpgrade.Keys.Concat(Seed?.JobAliases?.Keys ?? Enumerable.Empty<string>())
            .Distinct().Where(alias => alias != track && JobTrack(alias) == track);
        label = string.Join(" / ", upgrades.Prepend(track));
        jobFamilyLabels[track] = label;
        return label;
    }

    public string JobLabel(Check check) =>
        check.ActiveJobs is { Length: > 0 } ? check.JobLabel
        : check.JobTracks is { Length: > 1 } ? "an eligible combat job"
        : JobFamilyLabel(check.Job);

    public int JobCap(string job)
    {
        if (Seed is not { } seed)
            return 0;
        var track = JobTrack(job);
        if (seed.JobCapRules?.TryGetValue(track, out var rule) == true)
        {
            var count = CountItem(rule.Item);
            var cap = rule.StartingCap > 0
                ? rule.StartingCap + rule.LevelsPerItem * count
                : count == 0 ? 0 : rule.FirstUnlockCap + rule.LevelsPerItem * (count - 1);
            return rule.MaximumCap is { } maximum ? Math.Min(cap, maximum) : cap;
        }
        var item = seed.JobCapItems?.GetValueOrDefault(track) ?? (track switch
        {
            var starter when starter == seed.StartingClass => seed.CapItem,
            "CUL" => seed.CraftJobItem,
            _ => 0,
        });
        return (track == seed.StartingClass ? 5 : 0) + 5 * CountItem(item);
    }
    public bool HasItem(long id) => CountItem(id) > 0;
    public bool IsUnlock(long id) => id != LegacyFillerItemId && Seed is { } seed
        && seed.Items.ContainsKey(id) && seed.TrapMessages?.ContainsKey(id) != true;
    public bool IsChecked(long id) => checkedLocations.Contains(id);
    public bool IsPending(long id) => pending.Contains(id);
    public int CountItem(long id) => itemCounts.GetValueOrDefault(id);
    public string ItemName(long id)
    {
        var name = itemNames.GetValueOrDefault(id) ?? Seed?.Items.GetValueOrDefault(id) ?? $"Item {id}";
        if (DisplayNames == null || Seed == null)
            return name;
        if (regionsByItem.TryGetValue(id, out var region))
            return RegionName(region);
        return dutiesByName.TryGetValue(name, out var duty) ? RegionName(name, duty: duty) : name;
    }

    public string LocationName(Check check)
    {
        var name = locationNames.GetValueOrDefault(check.Id) ?? check.Name;
        return DisplayNames?.CheckName(check, name) ?? name;
    }

    public string RegionName(string name, uint territory = 0, uint duty = 0) =>
        DisplayNames?.Region(name, territory, duty) ?? name;

    public string CheckRegionName(Check check) =>
        RegionName(check.Zone, check.TerritoryId, check.Kind == "boss" ? check.GameDuty : 0);

    public static string DisplayAddress(string address) => address.StartsWith("wss://", StringComparison.OrdinalIgnoreCase)
        ? address[6..] : address;

    public void Connect(string address, string requestedSlot, string roomPassword, ulong character, string? firstClass = null)
    {
        if (Active)
            return;

        if (character == 0 || firstClass == "" || string.IsNullOrWhiteSpace(requestedSlot))
        {
            SetStatus("Log in to FFXIV and enter your Archipelago slot name.", error: true, repeat: true);
            return;
        }

        address = address.Trim();
        const string archipelagoScheme = "archipelago://";
        if (address.StartsWith(archipelagoScheme, StringComparison.OrdinalIgnoreCase))
            address = address[archipelagoScheme.Length..];
        var explicitScheme = address.Contains("://", StringComparison.Ordinal);
        var endpoint = explicitScheme ? address : $"https://{address}";
        if (!Uri.TryCreate(endpoint, UriKind.Absolute, out var uri)
            || uri.Host.Length == 0 || uri.UserInfo.Length != 0)
        {
            InvalidAddress();
            return;
        }

        var authority = address.Split('/', '?', '#')[0];
        var hasPort = authority[(authority.LastIndexOf(']') + 1)..].Contains(':');
        if (!explicitScheme && uri.IsLoopback)
            uri = new UriBuilder(uri) { Scheme = "http", Port = hasPort ? uri.Port : -1 }.Uri;

        var hostedRoom = HostedRoom.FromPage(uri);
        if (hostedRoom == null)
        {
            if (uri.Fragment.Length != 0 || (explicitScheme
                    ? uri.Scheme is not ("ws" or "wss")
                    : uri.Segments.Contains("room/", StringComparer.Ordinal)))
            {
                InvalidAddress();
                return;
            }
            if (!explicitScheme)
            {
                var scheme = uri.IsLoopback ? "ws" : "wss";
                var port = hasPort ? uri.Port : uri.AbsolutePath == "/" ? 38281 : -1;
                uri = new UriBuilder(uri) { Scheme = scheme, Port = port }.Uri;
            }
        }

        slot = requestedSlot.Trim();
        password = roomPassword;
        connectingCharacter = character;
        connectingClass = firstClass;
        roomSeed = null;
        roomSlotKey = null;
        trapCursor = 0;
        Seed = null;
        jobFamilyLabels.Clear();
        itemNames = new();
        locationNames = new();
        checksById = new();
        dutiesByName = new();
        regionsByItem = new();
        received.Clear();
        itemCounts.Clear();
        checkedLocations.Clear();
        sentChecks.Clear();
        pending = new();
        syncing = false;
        goalSent = false;
        roomMembers = [];
        roomSlots.Clear();
        roomStatuses.Clear();
        roomCheckTotals.Clear();
        nextRoomProgressRequest = DateTime.MinValue;
        otherItemNames.Clear();
        pendingSends.Clear();
        responseDeadline = null;
        connection = new ArchipelagoConnection(uri, hostedRoom);
        SetStatus(hostedRoom == null ? $"Connecting to {uri.Host}:{uri.Port}."
            : $"Looking up the Archipelago room on {uri.Host}.");
    }

    private void InvalidAddress() => SetStatus("Enter a server address such as localhost:38281 or an Archipelago room link.",
        error: true, repeat: true);

    public void Update(ulong character)
    {
        if (connection is not { } current)
            return;

        try
        {
            if (current.Opened && responseDeadline == null)
            {
                responseDeadline = DateTime.UtcNow.AddSeconds(15);
                SetStatus("WebSocket open. Waiting for Archipelago room information.");
            }
            while (current.Incoming.TryDequeue(out var packet))
            {
                Handle(packet);
                if (!Active)
                    return;
            }

            if (current.Completion.IsCompleted)
            {
                var failure = current.Completion.Exception?.InnerException;
                var stage = Seed != null ? "after login" : roomSeed != null ? "during slot login" : "before room information";
                var message = failure switch
                {
                    TimeoutException => failure.Message,
                    IOException when !current.Opened => failure.Message,
                    WebSocketException transport => $"WebSocket failed {stage} ({transport.WebSocketErrorCode}).",
                    JsonException => $"The server sent invalid JSON {stage}.",
                    null => $"The server closed the connection {stage} ({current.CloseStatus?.ToString() ?? "no close code"}).",
                    _ => $"Connection failed {stage} ({failure.GetType().Name}).",
                };
                Disconnect(message, error: true);
                return;
            }

            if (Seed == null && responseDeadline is { } deadline && DateTime.UtcNow >= deadline)
            {
                Disconnect(roomSeed == null
                    ? "The WebSocket opened, but Archipelago room information timed out. Check the room address."
                    : "The room did not answer the slot login. Check the host's server log.", error: true);
                return;
            }

            if (Seed == null || syncing)
                return;

            if (character != boundCharacter)
            {
                SetStatus("Log in to the character bound to this run.", error: true);
                return;
            }

            SetStatus("Connected");
            var unsent = pending.Where(id => !sentChecks.Contains(id)).ToArray();
            if (unsent.Length != 0 && current.Send(new { cmd = "LocationChecks", locations = unsent }))
                sentChecks.UnionWith(unsent);
            if (!goalSent && IsChecked(Seed.Goal) && current.Send(new { cmd = "StatusUpdate", status = 30 }))
            {
                goalSent = true;
                log?.Invoke("Goal completion sent to Archipelago.", false);
            }
        }
        catch (Exception ex) when (ex is JsonException or InvalidOperationException or
                                      KeyNotFoundException or FormatException or ArgumentException)
        {
            Disconnect($"Archipelago data error ({ex.GetType().Name}). Check the server and APWorld versions.", error: true);
        }
    }

    private void Handle(JsonElement packet)
    {
        switch (packet.GetProperty("cmd").GetString())
        {
            case "RoomInfo":
                if (roomSeed != null)
                    break;
                roomSeed = packet.GetProperty("seed_name").GetString()
                    ?? throw new JsonException("Missing room seed name.");
                if (packet.TryGetProperty("password", out var requiresPassword) &&
                    requiresPassword.ValueKind == JsonValueKind.True && password.Length == 0)
                {
                    Disconnect("This room requires a password. Enter it in /apxiv and reconnect.", error: true);
                    break;
                }
                responseDeadline = DateTime.UtcNow.AddSeconds(15);
                SetStatus("Archipelago room found. Signing in to the slot.");
                connection!.Send(new { cmd = "GetDataPackage", games = new[] { Game } });
                connection!.Send(new
                {
                    cmd = "Connect", game = Game, name = slot, password,
                    uuid = configuration.ClientId, tags = Array.Empty<string>(), items_handling = 7,
                    version = new { major = 0, minor = 6, build = 8, @class = "Version" },
                });
                password = "";
                break;
            case "DataPackage":
                if (packet.TryGetProperty("data", out var data) && data.TryGetProperty("games", out var games))
                {
                    foreach (var game in games.EnumerateObject())
                    {
                        if (game.Name == Game)
                        {
                            if (game.Value.TryGetProperty("item_name_to_id", out var items))
                                itemNames = ReadNames(items);
                            if (game.Value.TryGetProperty("location_name_to_id", out var locationsByName))
                                locationNames = ReadNames(locationsByName);
                        }
                        else if (pendingSends.Remove(game.Name, out var sends))
                        {
                            var names = game.Value.TryGetProperty("item_name_to_id", out var items)
                                ? ReadNames(items) : new Dictionary<long, string>();
                            otherItemNames[game.Name] = names;
                            foreach (var (item, sender, recipient) in sends)
                                AnnounceSend(sender, recipient, names.GetValueOrDefault(item) ?? $"Item {item}");
                        }
                    }
                }
                break;
            case "PrintJSON":
                if (Seed != null && packet.TryGetProperty("type", out var messageType))
                {
                    if (messageType.GetString() == "CommandResult")
                        UpdateRoomProgress(packet);
                    else if (messageType.GetString() == "ItemSend" && announceItem != null)
                        HandleItemSend(packet);
                }
                break;
            case "ConnectionRefused":
                var reasons = packet.GetProperty("errors").EnumerateArray().Select(error => error.GetString() switch
                {
                    "InvalidSlot" => "InvalidSlot. Enter the exact case-sensitive slot name shown in the room.",
                    "InvalidGame" => "InvalidGame. Choose a slot for FFXIV New Character.",
                    "InvalidPassword" => "InvalidPassword. Check the room password with the host.",
                    "IncompatibleVersion" => "IncompatibleVersion. Update the plugin or check the server's compatibility setting.",
                    "InvalidItemsHandling" => "InvalidItemsHandling. Check the plugin and server versions.",
                    _ => "The server returned an unrecognized login error.",
                });
                Disconnect($"Login refused. {string.Join(" ", reasons)}", error: true);
                break;
            case "InvalidPacket":
                const string invalidPacket = "The Archipelago server rejected a protocol packet.";
                if (Seed == null)
                    Disconnect(invalidPacket, error: true);
                else
                    log?.Invoke(invalidPacket, true);
                break;
            case "Connected":
                if (roomSeed == null || !packet.TryGetProperty("slot_data", out var slotData) ||
                    slotData.Deserialize<Seed>(JsonOptions) is not { Schema: 1, Checks: not null, Items: not null } seed)
                {
                    Disconnect("This slot does not use the supported FFXIV slot schema. Check the APWorld version.", error: true);
                    break;
                }
                if (connectingClass is not null && connectingClass != seed.StartingClass)
                {
                    Disconnect($"This slot starts as {seed.StartingClass}, but your character started as {connectingClass}.", error: true);
                    break;
                }
                var team = packet.GetProperty("team").GetRawText();
                var slotId = packet.GetProperty("slot").GetRawText();
                var key = JsonSerializer.Serialize(seed.StartingRegions == null
                    ? new[] { roomSeed, team, slotId }
                    : new[] { roomSeed, team, slotId, seed.StartingClass, seed.Goal.ToString() });
                if (configuration.Characters.TryGetValue(key, out boundCharacter) && boundCharacter != connectingCharacter)
                {
                    Disconnect("This seed slot is bound to another FFXIV character.", error: true);
                    break;
                }

                var checkedIds = packet.GetProperty("checked_locations");
                var known = packet.GetProperty("missing_locations").EnumerateArray()
                    .Concat(checkedIds.EnumerateArray()).Select(id => id.GetInt64()).ToHashSet();
                if (!known.SetEquals(seed.Checks.Select(check => check.Id)))
                {
                    Disconnect("The tracker catalog differs from the server's checks. Check the APWorld version.", error: true);
                    break;
                }
                boundCharacter = connectingCharacter;
                configuration.Characters[key] = boundCharacter;
                if (!configuration.PendingChecks.TryGetValue(key, out pending!))
                    configuration.PendingChecks[key] = pending = new HashSet<long>();
                Seed = seed;
                connectedTeam = packet.GetProperty("team").GetInt32();
                connectedSlot = packet.GetProperty("slot").GetInt32();
                jobFamilyLabels.Clear();
                checksById = seed.Checks.ToDictionary(check => check.Id);
                dutiesByName = seed.Checks.Where(check => check.Kind == "boss" && check.GameDuty != 0)
                    .GroupBy(check => check.Zone).ToDictionary(group => group.Key, group => group.First().GameDuty);
                regionsByItem = seed.Regions?.GroupBy(region => region.Value)
                    .ToDictionary(group => group.Key, group => group.First().Key) ?? new();
                roomSlotKey = key;
                trapCursor = configuration.TrapCursors.GetValueOrDefault(key);
                UpdateChecked(checkedIds);
                configuration.Save();
                if (packet.TryGetProperty("slot_info", out var slotInfo))
                    roomSlots = slotInfo.Deserialize<Dictionary<int, RoomSlot>>(JsonOptions) ?? new();
                UpdateRoomMembers(packet);
                var statusKeys = roomMembers.Select(StatusKey).ToArray();
                if (statusKeys.Length > 0)
                {
                    connection!.Send(new { cmd = "SetNotify", keys = statusKeys });
                    connection.Send(new { cmd = "Get", keys = statusKeys });
                }
                RequestRoomProgress();
                break;
            case "ReceivedItems":
                var index = packet.GetProperty("index").GetInt32();
                var previousCount = received.Count;
                if (index == 0)
                {
                    received.Clear();
                    itemCounts.Clear();
                    syncing = false;
                }
                if (index < 0 || index > received.Count)
                {
                    if (!syncing)
                    {
                        connection!.Send(new { cmd = "Sync" });
                        SetStatus("Item history is out of sync. Requesting the full item list.", error: true);
                    }
                    syncing = true;
                    break;
                }
                foreach (var item in packet.GetProperty("items").EnumerateArray().Skip(received.Count - index))
                {
                    var id = item.GetProperty("item").GetInt64();
                    received.Add(id);
                    itemCounts[id] = CountItem(id) + 1;
                    if (announceItem != null && Seed != null && received.Count > previousCount)
                        AnnounceReceipt(id, item.TryGetProperty("player", out var sender) ? sender.GetInt32() : 0);
                }
                break;
            case "RoomUpdate":
                if (packet.TryGetProperty("checked_locations", out var locations))
                    UpdateChecked(locations);
                UpdateRoomMembers(packet);
                break;
            case "Retrieved":
                foreach (var value in packet.GetProperty("keys").EnumerateObject())
                    UpdateRoomStatus(value.Name, value.Value);
                break;
            case "SetReply":
                if (packet.GetProperty("key").GetString() is { } statusKey)
                    UpdateRoomStatus(statusKey, packet.GetProperty("value"));
                break;
        }
    }

    private string PlayerName(int id)
    {
        var member = roomMembers.FirstOrDefault(player => player.Team == connectedTeam && player.Slot == id);
        return member is { Alias.Length: > 0 } ? member.Alias
            : member?.Name ?? roomSlots.GetValueOrDefault(id)?.Name ?? (id == connectedSlot ? slot : $"Slot {id}");
    }

    private void AnnounceReceipt(long item, int sender)
    {
        var player = PlayerName(connectedSlot);
        var name = ItemName(item);
        announceItem?.Invoke(new ItemChatMessage(player, sender == connectedSlot ? " got their " : " received ",
            name, sender > 0 && sender != connectedSlot ? $" from {PlayerName(sender)}" : null, IsLevelCap(item, name)));
    }

    private bool IsLevelCap(long id, string name) =>
        name.EndsWith(" +5 Levels", StringComparison.Ordinal) ||
        Seed is { } seed && (seed.CapItem == id || seed.JobCapItems?.ContainsValue(id) == true ||
                            seed.JobCapRules?.Values.Any(rule => rule.Item == id) == true);

    private void HandleItemSend(JsonElement packet)
    {
        var item = packet.GetProperty("item");
        var recipient = packet.GetProperty("receiving").GetInt32();
        // ReceivedItems is authoritative for incoming items, including self-sends.
        if (recipient == connectedSlot)
            return;

        var sender = item.GetProperty("player").GetInt32();
        var id = item.GetProperty("item").GetInt64();
        var game = roomSlots.GetValueOrDefault(recipient)?.Game;
        if (game == Game)
        {
            var name = ItemName(id);
            AnnounceSend(sender, recipient, name, IsLevelCap(id, name));
        }
        else if (game == null)
            AnnounceSend(sender, recipient, $"Item {id}");
        else if (otherItemNames.TryGetValue(game, out var names))
            AnnounceSend(sender, recipient, names.GetValueOrDefault(id) ?? $"Item {id}");
        else if (pendingSends.TryGetValue(game, out var sends))
            sends.Add((id, sender, recipient));
        else
        {
            pendingSends[game] = [(id, sender, recipient)];
            connection!.Send(new { cmd = "GetDataPackage", games = new[] { game } });
        }
    }

    private void AnnounceSend(int sender, int recipient, string item, bool isLevelCap = false) =>
        announceItem?.Invoke(sender == recipient
            ? new ItemChatMessage(PlayerName(sender), " got their ", item, IsLevelCap: isLevelCap)
            : new ItemChatMessage(PlayerName(sender), " sent ", item, $" to {PlayerName(recipient)}", isLevelCap));

    private static string StatusKey(RoomMember member) => $"_read_client_status_{member.Team}_{member.Slot}";

    private void UpdateRoomMembers(JsonElement packet)
    {
        if (packet.TryGetProperty("players", out var players))
            roomMembers = (players.Deserialize<RoomMember[]>(JsonOptions) ?? [])
                .Where(player => roomSlots.GetValueOrDefault(player.Slot) is null or { Type: 1 })
                .OrderBy(player => player.Team).ThenBy(player => player.Slot).ToArray();
    }

    private void UpdateRoomStatus(string key, JsonElement value)
    {
        if (value.ValueKind == JsonValueKind.Number && value.TryGetInt32(out var status) &&
            roomMembers.Any(member => StatusKey(member) == key))
            roomStatuses[key] = status;
    }

    private void UpdateRoomProgress(JsonElement packet)
    {
        if (!packet.TryGetProperty("data", out var parts) || parts.ValueKind != JsonValueKind.Array)
            return;
        var text = string.Concat(parts.EnumerateArray()
            .Where(part => part.ValueKind == JsonValueKind.Object && part.TryGetProperty("text", out var value) &&
                           value.ValueKind == JsonValueKind.String)
            .Select(part => part.GetProperty("text").GetString()));
        var lines = text.Split('\n', StringSplitOptions.TrimEntries);
        if (lines[0] != $"Player Status on team {connectedTeam}:")
            return;

        var teammates = roomMembers.Where(member => member.Team == connectedTeam)
            .ToLookup(member => string.IsNullOrEmpty(member.Alias) ? member.Name : member.Alias);
        roomCheckTotals.Clear();
        foreach (var line in lines.Skip(1))
        {
            var match = RoomStatusLine.Match(line);
            if (!match.Success || !int.TryParse(match.Groups["checks"].Value, out var checks) ||
                !int.TryParse(match.Groups["total"].Value, out var total) || checks > total)
                continue;
            var candidates = teammates[match.Groups["name"].Value];
            if (candidates.Count() == 1)
                roomCheckTotals[candidates.First().Slot] = new(checks, total, match.Groups["state"].Value == "has finished");
        }
    }

    private static Dictionary<long, string> ReadNames(JsonElement names) => names.EnumerateObject()
        .GroupBy(entry => entry.Value.GetInt64())
        .ToDictionary(group => group.Key, group => group.First().Name);

    private void UpdateChecked(JsonElement locations)
    {
        foreach (var id in locations.EnumerateArray())
            checkedLocations.Add(id.GetInt64());

        var confirmed = pending.Where(checkedLocations.Contains).ToArray();
        if (confirmed.Length != 0)
        {
            pending.ExceptWith(confirmed);
            configuration.Save();
            foreach (var id in confirmed)
                if (checksById.TryGetValue(id, out var check))
                    log?.Invoke($"Check confirmed. {LocationName(check)}", false);
        }
    }

    public bool CanReport(ulong character) =>
        character != 0 && character == boundCharacter && Seed != null && !syncing &&
        connection is { Completion.IsCompleted: false };

    public string? TakeTrap(ulong character)
    {
        if (!CanReport(character) || roomSlotKey is not { } key || Seed?.TrapMessages is not { Count: > 0 } traps)
            return null;

        while (trapCursor < received.Count)
        {
            var item = received[trapCursor++];
            if (!traps.TryGetValue(item, out var message))
                continue;

            configuration.TrapCursors[key] = trapCursor;
            configuration.Save();
            return message;
        }
        return null;
    }

    public string? Blocker(Check check)
    {
        if (Seed is not { } seed)
            return "Waiting for slot data";
        if (check.Items.FirstOrDefault(id => !HasItem(id)) is var missing && missing != 0)
            return $"Needs {ItemName(missing)}";
        if (check.Checks.FirstOrDefault(id => !IsChecked(id) && !IsPending(id)) is var prerequisite && prerequisite != 0)
            return checksById.TryGetValue(prerequisite, out var previous)
                ? $"Needs {LocationName(previous)}" : $"Needs check {prerequisite}";
        if (check.AnyChecks is { Length: > 0 } alternatives &&
            !alternatives.Any(id => IsChecked(id) || IsPending(id)))
            return "Needs one of the preceding checks";
        var hasCap = check.Kind is "craft" or "gather" or "fish"
            ? JobCap(check.Job) >= Math.Max(1, check.Level)
            : check.JobTracks is { Length: > 0 } tracks
                ? tracks.Any(track => JobCap(track) >= check.Level)
                : JobCap(check.Job) >= check.Level;
        if (!hasCap)
            return $"Needs {JobLabel(check)} cap {check.Level}";
        return null;
    }

    public void Report(Check check, ulong character)
    {
        if (CanReport(character) && !IsChecked(check.Id) && Blocker(check) == null && pending.Add(check.Id))
            configuration.Save();
    }

    private void SetStatus(string status, bool error = false, bool repeat = false)
    {
        if (repeat || Status != status)
            log?.Invoke(status, error);
        Status = status;
    }

    public void Disconnect(string status = "Disconnected", bool error = false)
    {
        connection?.Dispose();
        connection = null;
        password = "";
        SetStatus(status, error);
    }

    public void Dispose() => Disconnect();
}
