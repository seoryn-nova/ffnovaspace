using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Security;
using System.Net.Sockets;
using System.Text;
using System.Threading.Tasks;
using UnityEngine;

/// <summary>
/// FFNOVA diagnostic guest-session connector.
/// Speaks the custom FFNOVA protobuf TCP protocol, not Garena's original
/// Free Fire 1.62.2 protocol. It establishes a guest session and heartbeat
/// only; match gameplay replication is not implemented by this component.
/// </summary>
public sealed class NetworkInitializer : MonoBehaviour
{
    private const uint ClientHelloId = 1;
    private const uint ServerHelloId = 2;
    private const uint HeartbeatId = 12;
    private const uint HeartbeatAckId = 13;
    private const uint ErrorResponseId = 14;
    private const int MaxFrameBytes = 16 * 1024 * 1024;

    [SerializeField] private string _gatewayHost = "127.0.0.1";
    [SerializeField] private int _gatewayPort = 7777;
    [SerializeField] private bool _autoConnect = true;
    [SerializeField] private float _connectDelay = 1f;
    [SerializeField] private bool _useTls = false;
    [SerializeField] private string _tlsServerName = "";

    private readonly object _stateLock = new object();
    private TcpClient _activeClient;
    private volatile bool _running;
    private volatile bool _connected;
    private Task _connectionLoop;
    private string _sessionToken = "";
    private string _serverId = "";
    private string _lastError = "";
    private string _reportedError = "";
    private uint _heartbeatSequence;
    private string _deviceId;
    private string _platform;

    public bool IsConnected { get { return _connected; } }
    public string SessionToken { get { lock (_stateLock) return _sessionToken; } }
    public string ServerId { get { lock (_stateLock) return _serverId; } }
    public string LastError { get { lock (_stateLock) return _lastError; } }

    private void Start()
    {
        if (!_autoConnect)
            return;

        if (string.IsNullOrWhiteSpace(_gatewayHost) || _gatewayPort < 1 || _gatewayPort > 65535)
        {
            SetError("NetworkInitializer has an invalid gateway host or port.");
            return;
        }

        _deviceId = string.Empty; // device_id is optional in the FFNOVA guest ClientHello.
        _platform = Application.platform.ToString();
        _running = true;
        _connectionLoop = Task.Run((Func<Task>)RunConnectionLoopAsync);
    }

    private void Update()
    {
        string error = LastError;
        if (!string.IsNullOrEmpty(error) && error != _reportedError)
        {
            _reportedError = error;
            Debug.LogWarning("[FFNOVA Network] " + error, this);
        }
    }

    private void OnDestroy()
    {
        _running = false;
        CloseActiveClient();
    }

    private async Task RunConnectionLoopAsync()
    {
        int retryDelayMs = 2000;
        int initialDelayMs = (int)Math.Max(0f, _connectDelay * 1000f);
        if (initialDelayMs > 0)
            await Task.Delay(initialDelayMs).ConfigureAwait(false);

        while (_running)
        {
            TcpClient client = new TcpClient();
            Stream stream = null;
            try
            {
                Task connectTask = client.ConnectAsync(_gatewayHost, _gatewayPort);
                Task completed = await Task.WhenAny(connectTask, Task.Delay(7000)).ConfigureAwait(false);
                if (completed != connectTask)
                    throw new TimeoutException("TCP connection timed out.");
                await connectTask.ConfigureAwait(false);

                stream = client.GetStream();
                if (_useTls)
                {
                    string targetHost = string.IsNullOrWhiteSpace(_tlsServerName) ? _gatewayHost : _tlsServerName;
                    SslStream tls = new SslStream(stream, false);
                    await tls.AuthenticateAsClientAsync(targetHost).ConfigureAwait(false);
                    stream = tls;
                }

                lock (_stateLock)
                    _activeClient = client;

                byte[] hello = BuildClientHello("1.62.2", "1", _deviceId, _platform);
                await WriteFrameAsync(stream, BuildEnvelope(ClientHelloId, hello)).ConfigureAwait(false);

                Task<Envelope> helloRead = ReadFrameAsync(stream);
                completed = await Task.WhenAny(helloRead, Task.Delay(7000)).ConfigureAwait(false);
                if (completed != helloRead)
                    throw new TimeoutException("ServerHello was not received within 7 seconds.");

                Envelope serverHello = await helloRead.ConfigureAwait(false);
                if (serverHello.MessageId == ErrorResponseId)
                    throw new IOException("Server rejected ClientHello: " + ReadErrorMessage(serverHello.Payload));
                if (serverHello.MessageId != ServerHelloId)
                    throw new InvalidDataException("Expected ServerHello (message 2), received " + serverHello.MessageId + ".");

                ParseServerHello(serverHello.Payload);
                _connected = true;
                SetError("");
                retryDelayMs = 2000;

                while (_running && client.Connected)
                {
                    await Task.Delay(15000).ConfigureAwait(false);
                    if (!_running)
                        break;

                    uint sequence = unchecked(++_heartbeatSequence);
                    byte[] heartbeat = BuildHeartbeat(GetUnixTimeMilliseconds(), sequence);
                    await WriteFrameAsync(stream, BuildEnvelope(HeartbeatId, heartbeat)).ConfigureAwait(false);

                    Task<Envelope> heartbeatRead = ReadFrameAsync(stream);
                    completed = await Task.WhenAny(heartbeatRead, Task.Delay(7000)).ConfigureAwait(false);
                    if (completed != heartbeatRead)
                        throw new TimeoutException("Heartbeat acknowledgement timed out.");

                    Envelope ack = await heartbeatRead.ConfigureAwait(false);
                    if (ack.MessageId == ErrorResponseId)
                        throw new IOException("Server returned an error: " + ReadErrorMessage(ack.Payload));
                    if (ack.MessageId != HeartbeatAckId)
                        throw new InvalidDataException("Expected HeartbeatAck (message 13), received " + ack.MessageId + ".");
                }
            }
            catch (Exception ex)
            {
                if (_running)
                    SetError(ex.GetType().Name + ": " + ex.Message);
            }
            finally
            {
                _connected = false;
                if (stream != null)
                {
                    try { stream.Dispose(); } catch { }
                }
                try { client.Close(); } catch { }

                lock (_stateLock)
                {
                    if (ReferenceEquals(_activeClient, client))
                        _activeClient = null;
                    _sessionToken = "";
                    _serverId = "";
                }
            }

            if (_running)
            {
                await Task.Delay(retryDelayMs).ConfigureAwait(false);
                retryDelayMs = Math.Min(retryDelayMs * 2, 15000);
            }
        }
    }

    private void CloseActiveClient()
    {
        lock (_stateLock)
        {
            if (_activeClient == null)
                return;
            try { _activeClient.Close(); } catch { }
            _activeClient = null;
        }
    }

    private void SetError(string value)
    {
        lock (_stateLock)
            _lastError = value ?? "";
    }

    private static byte[] BuildClientHello(string clientVersion, string protocolVersion, string deviceId, string platform)
    {
        List<byte> payload = new List<byte>(128);
        WriteStringField(payload, 1, clientVersion);
        WriteStringField(payload, 2, protocolVersion);
        WriteStringField(payload, 3, deviceId ?? "");
        WriteStringField(payload, 4, platform ?? "");
        return payload.ToArray();
    }

    private static byte[] BuildHeartbeat(long timestamp, uint sequence)
    {
        List<byte> payload = new List<byte>(24);
        WriteVarintField(payload, 1, unchecked((ulong)timestamp));
        WriteVarintField(payload, 2, sequence);
        return payload.ToArray();
    }

    private static byte[] BuildEnvelope(uint messageId, byte[] payload)
    {
        List<byte> envelope = new List<byte>(payload.Length + 16);
        WriteVarintField(envelope, 1, messageId);
        WriteBytesField(envelope, 2, payload);
        return envelope.ToArray();
    }

    private static async Task WriteFrameAsync(Stream stream, byte[] envelope)
    {
        if (envelope == null || envelope.Length == 0 || envelope.Length > MaxFrameBytes)
            throw new InvalidDataException("Outbound frame length is invalid.");

        byte[] frame = new byte[4 + envelope.Length];
        uint length = (uint)envelope.Length;
        frame[0] = (byte)(length >> 24);
        frame[1] = (byte)(length >> 16);
        frame[2] = (byte)(length >> 8);
        frame[3] = (byte)length;
        Buffer.BlockCopy(envelope, 0, frame, 4, envelope.Length);
        await stream.WriteAsync(frame, 0, frame.Length).ConfigureAwait(false);
        await stream.FlushAsync().ConfigureAwait(false);
    }

    private static async Task<Envelope> ReadFrameAsync(Stream stream)
    {
        byte[] header = await ReadExactAsync(stream, 4).ConfigureAwait(false);
        uint length = ((uint)header[0] << 24) | ((uint)header[1] << 16) | ((uint)header[2] << 8) | header[3];
        if (length == 0 || length > MaxFrameBytes)
            throw new InvalidDataException("Inbound frame length is invalid: " + length + ".");
        byte[] data = await ReadExactAsync(stream, (int)length).ConfigureAwait(false);
        return ParseEnvelope(data);
    }

    private static async Task<byte[]> ReadExactAsync(Stream stream, int count)
    {
        byte[] buffer = new byte[count];
        int offset = 0;
        while (offset < count)
        {
            int read = await stream.ReadAsync(buffer, offset, count - offset).ConfigureAwait(false);
            if (read <= 0)
                throw new EndOfStreamException("Gateway closed the connection.");
            offset += read;
        }
        return buffer;
    }

    private static Envelope ParseEnvelope(byte[] data)
    {
        Envelope result = new Envelope();
        int offset = 0;
        while (offset < data.Length)
        {
            ulong tag = ReadVarint(data, ref offset);
            int field = (int)(tag >> 3);
            int wire = (int)(tag & 7);
            if (field == 1 && wire == 0)
                result.MessageId = (uint)ReadVarint(data, ref offset);
            else if (field == 2 && wire == 2)
                result.Payload = ReadLengthDelimited(data, ref offset);
            else
                SkipField(data, ref offset, wire);
        }
        return result;
    }

    private void ParseServerHello(byte[] payload)
    {
        int offset = 0;
        uint protocolVersion = 0;
        string token = "";
        string serverId = "";
        while (offset < payload.Length)
        {
            ulong tag = ReadVarint(payload, ref offset);
            int field = (int)(tag >> 3);
            int wire = (int)(tag & 7);
            if (field == 1 && wire == 0)
                protocolVersion = (uint)ReadVarint(payload, ref offset);
            else if ((field == 2 || field == 5) && wire == 2)
            {
                string value = Encoding.UTF8.GetString(ReadLengthDelimited(payload, ref offset));
                if (field == 2) token = value;
                else serverId = value;
            }
            else
                SkipField(payload, ref offset, wire);
        }

        if (protocolVersion != 1)
            throw new InvalidDataException("Unsupported FFNOVA protocol version: " + protocolVersion + ".");
        if (string.IsNullOrEmpty(token))
            throw new InvalidDataException("ServerHello did not contain a guest session token.");

        lock (_stateLock)
        {
            _sessionToken = token;
            _serverId = serverId;
        }
    }

    private static string ReadErrorMessage(byte[] payload)
    {
        int offset = 0;
        string message = "Unknown server error";
        while (offset < payload.Length)
        {
            ulong tag = ReadVarint(payload, ref offset);
            int field = (int)(tag >> 3);
            int wire = (int)(tag & 7);
            if (field == 2 && wire == 2)
                message = Encoding.UTF8.GetString(ReadLengthDelimited(payload, ref offset));
            else
                SkipField(payload, ref offset, wire);
        }
        return message;
    }

    private static void WriteStringField(List<byte> output, int field, string value)
    {
        WriteBytesField(output, field, Encoding.UTF8.GetBytes(value ?? ""));
    }

    private static void WriteBytesField(List<byte> output, int field, byte[] value)
    {
        WriteVarint(output, (ulong)((field << 3) | 2));
        WriteVarint(output, (ulong)value.Length);
        output.AddRange(value);
    }

    private static void WriteVarintField(List<byte> output, int field, ulong value)
    {
        WriteVarint(output, (ulong)(field << 3));
        WriteVarint(output, value);
    }

    private static void WriteVarint(List<byte> output, ulong value)
    {
        while (value >= 0x80)
        {
            output.Add((byte)((value & 0x7F) | 0x80));
            value >>= 7;
        }
        output.Add((byte)value);
    }

    private static ulong ReadVarint(byte[] data, ref int offset)
    {
        ulong value = 0;
        int shift = 0;
        while (true)
        {
            if (offset >= data.Length || shift >= 64)
                throw new InvalidDataException("Malformed Protobuf varint.");
            byte current = data[offset++];
            value |= (ulong)(current & 0x7F) << shift;
            if ((current & 0x80) == 0)
                return value;
            shift += 7;
        }
    }

    private static byte[] ReadLengthDelimited(byte[] data, ref int offset)
    {
        ulong length = ReadVarint(data, ref offset);
        if (length > (ulong)(data.Length - offset))
            throw new InvalidDataException("Malformed Protobuf length-delimited field.");
        byte[] result = new byte[(int)length];
        Buffer.BlockCopy(data, offset, result, 0, (int)length);
        offset += (int)length;
        return result;
    }

    private static void SkipField(byte[] data, ref int offset, int wire)
    {
        switch (wire)
        {
            case 0:
                ReadVarint(data, ref offset);
                return;
            case 1:
                Advance(data, ref offset, 8);
                return;
            case 2:
                ulong length = ReadVarint(data, ref offset);
                if (length > int.MaxValue)
                    throw new InvalidDataException("Protobuf field is too large.");
                Advance(data, ref offset, (int)length);
                return;
            case 5:
                Advance(data, ref offset, 4);
                return;
            default:
                throw new InvalidDataException("Unsupported Protobuf wire type: " + wire + ".");
        }
    }

    private static void Advance(byte[] data, ref int offset, int count)
    {
        if (count < 0 || offset > data.Length - count)
            throw new InvalidDataException("Protobuf field extends beyond the message.");
        offset += count;
    }

    private static long GetUnixTimeMilliseconds()
    {
        return (long)(DateTime.UtcNow - new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc)).TotalMilliseconds;
    }

    private sealed class Envelope
    {
        public uint MessageId;
        public byte[] Payload = new byte[0];
    }
}