# FFNOVA backend deployment notes

## Launcher endpoint

The checked-in Assets/Scenes/Launcher.unity currently configures:
- _gatewayHost = 10.21.248.113
- _gatewayPort = 39001
- _useTls = 1

The Go server defaults are different:
- Raw TCP: 127.0.0.1:7777
- WebSocket diagnostics: 127.0.0.1:7778

The server must be started with an explicit reachable TCP bind address and
port. Example (replace certificate paths and endpoint with deployment values):

```bash
cd Backend
go run ./Server \
  -addr 0.0.0.0:39001 \
  -ws-addr 127.0.0.1:7778 \
  -tls-cert /etc/ffnova/server.crt \
  -tls-key /etc/ffnova/server.key
```

The server deliberately refuses a non-loopback TCP listener without both TLS
certificate and key. Do not bypass that guard or disable certificate validation.

## Unity client TLS

- Keep _useTls: 1 for a non-loopback server.
- If the certificate includes the server IP as an IP Subject Alternative Name,
  leave _tlsServerName empty; the client validates against _gatewayHost.
- If the certificate is issued to a DNS name, set _gatewayHost to a routable
  DNS name or set _tlsServerName to the certificate's DNS name.
- The address 10.21.248.113 is a private-network address. A client outside that
  network cannot reach it over the public internet without private routing, a
  VPN, or a public endpoint. Do not assume it is the VPS public address.

## Protocol scope

The Unity NetworkInitializer uses the custom FFNOVA protocol: 4-byte big-endian
frame length, Protobuf Envelope, ClientHello / ServerHello, and Heartbeat /
HeartbeatAck. This authenticates a diagnostic anonymous guest session with
this FFNOVA backend. It is not Garena's original Free Fire 1.62.2 network
protocol and does not implement movement, combat, or in-match state replication.

## Minimum verification sequence

1. Confirm the TCP listener is bound to the intended interface and port.
2. Confirm the certificate SAN matches the Unity client TLS server name.
3. Confirm network firewall rules allow inbound TCP on the configured port.
4. Run the Unity client and verify NetworkInitializer.IsConnected becomes true.
5. Verify a server-side ClientHello / ServerHello exchange and heartbeat logs.
6. Only after that, implement and test separate lobby and match state messages.