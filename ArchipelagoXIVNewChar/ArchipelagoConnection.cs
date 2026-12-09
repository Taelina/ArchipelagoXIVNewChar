using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Net.WebSockets;
using System.Text.Json;
using System.Threading;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace ArchipelagoXIVNewChar;

internal sealed class ArchipelagoConnection : IDisposable
{
    private readonly CancellationTokenSource cancellation = new();
    private readonly Channel<byte[]> outgoing = Channel.CreateUnbounded<byte[]>();
    public readonly ConcurrentQueue<JsonElement> Incoming = new();
    private volatile bool opened;
    public bool Opened => opened;
    public WebSocketCloseStatus? CloseStatus { get; private set; }
    public string? TrackerLink { get; private set; }
    public Uri Address { get; private set; }
    public Task Completion { get; }

    public ArchipelagoConnection(Uri address, HostedRoom? room = null)
    {
        Address = address;
        Completion = RunAsync(address, room);
    }

    public bool Send<T>(T packet) =>
        outgoing.Writer.TryWrite(JsonSerializer.SerializeToUtf8Bytes(new[] { packet }));

    private async Task RunAsync(Uri address, HostedRoom? room)
    {
        using var socket = new ClientWebSocket();
        socket.Options.CollectHttpResponseDetails = true;
        var token = cancellation.Token;
        try
        {
            if (room != null)
            {
                (address, TrackerLink) = await room.ResolveAsync(token).ConfigureAwait(false);
                Address = address;
            }
            await OpenAsync(socket, address, token).ConfigureAwait(false);
            opened = true;
            var receive = ReceiveAsync(socket, token);
            var send = SendAsync(socket, token);
            var finished = await Task.WhenAny(receive, send).ConfigureAwait(false);
            try
            {
                await finished.ConfigureAwait(false);
            }
            finally
            {
                await cancellation.CancelAsync().ConfigureAwait(false);
                try { await Task.WhenAll(receive, send).ConfigureAwait(false); }
                catch (Exception) when (!finished.IsFaulted) { }
            }
        }
        finally
        {
            outgoing.Writer.TryComplete();
        }
    }

    private static async Task OpenAsync(ClientWebSocket socket, Uri address, CancellationToken token)
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(token);
        timeout.CancelAfter(TimeSpan.FromSeconds(15));
        try
        {
            await socket.ConnectAsync(address, timeout.Token).ConfigureAwait(false);
        }
        catch (OperationCanceledException) when (!token.IsCancellationRequested)
        {
            throw new TimeoutException("Timed out opening the WebSocket. Check the host, port, and firewall.");
        }
        catch (WebSocketException exception)
        {
            var socketError = exception.GetBaseException() as SocketException;
            var reason = socket.HttpStatusCode != 0
                ? $"HTTP {(int)socket.HttpStatusCode} ({socket.HttpStatusCode})"
                : socketError?.SocketErrorCode.ToString() ?? exception.WebSocketErrorCode.ToString();
            var advice = socket.HttpStatusCode == HttpStatusCode.OK
                ? "Use the room's Connect address shown on its web page."
                : "Check the room's host, port, and ws:// or wss:// scheme.";
            throw new IOException($"Could not open the WebSocket ({reason}). {advice}");
        }
    }

    private async Task ReceiveAsync(ClientWebSocket socket, CancellationToken token)
    {
        var buffer = new byte[8192];
        using var message = new MemoryStream();
        while (!token.IsCancellationRequested)
        {
            var frame = await socket.ReceiveAsync(buffer.AsMemory(), token).ConfigureAwait(false);
            if (frame.MessageType == WebSocketMessageType.Close)
            {
                CloseStatus = socket.CloseStatus;
                return;
            }
            message.Write(buffer, 0, frame.Count);
            if (message.Length > 8 * 1024 * 1024)
                throw new InvalidDataException("Archipelago message exceeded 8 MiB.");
            if (!frame.EndOfMessage)
                continue;

            using var document = JsonDocument.Parse(message.GetBuffer().AsMemory(0, (int)message.Length));
            foreach (var packet in document.RootElement.EnumerateArray())
                Incoming.Enqueue(packet.Clone());
            message.SetLength(0);
        }
    }

    private async Task SendAsync(ClientWebSocket socket, CancellationToken token)
    {
        await foreach (var packet in outgoing.Reader.ReadAllAsync(token).ConfigureAwait(false))
            await socket.SendAsync(packet.AsMemory(), WebSocketMessageType.Text, true, token).ConfigureAwait(false);
    }

    public void Dispose()
    {
        cancellation.Cancel();
        _ = Completion.ContinueWith(task =>
        {
            _ = task.Exception;
            cancellation.Dispose();
        }, TaskScheduler.Default);
    }
}
