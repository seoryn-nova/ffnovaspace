package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"net"
	"testing"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/gateway"
	"ffnova/backend/server/lobby"
	"ffnova/backend/server/matchmaking"
	"ffnova/backend/server/session"

	"google.golang.org/protobuf/proto"
)

type csTCPTestClient struct {
	conn    net.Conn
	session *session.Session
	account uint64
}

func writeCSTestEnvelope(t *testing.T, conn net.Conn, messageID protocol.MessageId, payload proto.Message) {
	t.Helper()

	body, err := proto.Marshal(payload)
	if err != nil {
		t.Fatalf("marshal request payload: %v", err)
	}
	envelope, err := proto.Marshal(&protocol.Envelope{
		MessageId: uint32(messageID),
		Payload:   body,
	})
	if err != nil {
		t.Fatalf("marshal request envelope: %v", err)
	}

	frame := make([]byte, 4+len(envelope))
	binary.BigEndian.PutUint32(frame[:4], uint32(len(envelope)))
	copy(frame[4:], envelope)

	_ = conn.SetWriteDeadline(time.Now().Add(3 * time.Second))
	for len(frame) > 0 {
		n, writeErr := conn.Write(frame)
		if writeErr != nil {
			t.Fatalf("write TCP frame: %v", writeErr)
		}
		if n == 0 {
			t.Fatal("write TCP frame: zero-byte write")
		}
		frame = frame[n:]
	}
}

func readCSTestEnvelope(t *testing.T, conn net.Conn) *protocol.Envelope {
	t.Helper()

	_ = conn.SetReadDeadline(time.Now().Add(3 * time.Second))
	var header [4]byte
	if _, err := io.ReadFull(conn, header[:]); err != nil {
		t.Fatalf("read TCP frame header: %v", err)
	}
	length := binary.BigEndian.Uint32(header[:])
	if length == 0 || length > session.MaxMessageSize {
		t.Fatalf("invalid server frame length: %d", length)
	}

	payload := make([]byte, length)
	if _, err := io.ReadFull(conn, payload); err != nil {
		t.Fatalf("read TCP frame payload: %v", err)
	}
	var envelope protocol.Envelope
	if err := proto.Unmarshal(payload, &envelope); err != nil {
		t.Fatalf("unmarshal server envelope: %v", err)
	}
	return &envelope
}

func TestClashSquadEightTCPClientsReceiveSameFourVersusFourMatch(t *testing.T) {
	gw := gateway.NewGateway()
	lobbyManager := lobby.NewManager()
	matchManager := matchmaking.NewManager()

	gw.SetLobbyManager(lobbyManager)
	gw.SetMatchmakingManager(matchManager)
	lobbyManager.SetGateway(gw)
	matchManager.SetLobbyManager(lobbyManager)
	matchManager.SetGateway(gw)

	clients := make([]csTCPTestClient, 0, 8)
	t.Cleanup(func() {
		for _, client := range clients {
			client.session.Close()
			_ = client.conn.Close()
		}
	})

	for i := 0; i < 8; i++ {
		listener, listenErr := net.Listen("tcp", "127.0.0.1:0")
		if listenErr != nil {
			t.Fatalf("client %d: listen for TCP test session: %v", i+1, listenErr)
		}
		clientConn, dialErr := net.DialTimeout("tcp", listener.Addr().String(), 3*time.Second)
		if dialErr != nil {
			_ = listener.Close()
			t.Fatalf("client %d: dial TCP test session: %v", i+1, dialErr)
		}
		serverConn, acceptErr := listener.Accept()
		_ = listener.Close()
		if acceptErr != nil {
			_ = clientConn.Close()
			t.Fatalf("client %d: accept TCP test session: %v", i+1, acceptErr)
		}
		accountID := uint64(1001 + i)
		serverSession := session.NewTCPSession(serverConn, gw)
		serverSession.Player().AccountID = accountID
		serverSession.Player().Name = fmt.Sprintf("CS-Test-%d", i+1)
		go serverSession.Run()

		clients = append(clients, csTCPTestClient{
			conn:    clientConn,
			session: serverSession,
			account: accountID,
		})

		writeCSTestEnvelope(t, clientConn, protocol.MessageId_MatchmakingRequest, &protocol.MatchmakingRequest{
			GameMode:     "clash_squad",
			PreferredMap: "bermuda",
			PartySize:    1,
			MinPlayers:   1,
		})

		responseEnvelope := readCSTestEnvelope(t, clientConn)
		if got := protocol.MessageId(responseEnvelope.MessageId); got != protocol.MessageId_MatchmakingResponse {
			t.Fatalf("client %d: expected MatchmakingResponse, got message ID %d", i+1, got)
		}
		var response protocol.MatchmakingResponse
		if err := proto.Unmarshal(responseEnvelope.Payload, &response); err != nil {
			t.Fatalf("client %d: unmarshal MatchmakingResponse: %v", i+1, err)
		}
		if !response.Success {
			t.Fatalf("client %d: matchmaking rejected: %s", i+1, response.ErrorMessage)
		}
	}

	matchManager.ProcessQueue()

	var expectedMatchID string
	var expectedRoster = make(map[uint64]bool, 8)
	for _, client := range clients {
		expectedRoster[client.account] = true
	}

	for i, client := range clients {
		envelope := readCSTestEnvelope(t, client.conn)
		if got := protocol.MessageId(envelope.MessageId); got != protocol.MessageId_MatchPrepare {
			t.Fatalf("client %d: expected MatchPrepare, got message ID %d", i+1, got)
		}

		var prepare protocol.MatchPrepare
		if err := proto.Unmarshal(envelope.Payload, &prepare); err != nil {
			t.Fatalf("client %d: unmarshal MatchPrepare: %v", i+1, err)
		}
		if prepare.MatchId == "" {
			t.Fatalf("client %d: empty match ID", i+1)
		}
		if i == 0 {
			expectedMatchID = prepare.MatchId
		} else if prepare.MatchId != expectedMatchID {
			t.Fatalf("client %d: match ID %q differs from %q", i+1, prepare.MatchId, expectedMatchID)
		}
		if prepare.SceneName == "" {
			t.Fatalf("client %d: empty scene name", i+1)
		}
		if prepare.RoundTimeLimit != 300 {
			t.Fatalf("client %d: round time limit = %d, want 300", i+1, prepare.RoundTimeLimit)
		}
		if prepare.RoundsToWin != 4 {
			t.Fatalf("client %d: rounds to win = %d, want 4 for best-of-seven CS", i+1, prepare.RoundsToWin)
		}
		if len(prepare.Teams) != 2 {
			t.Fatalf("client %d: got %d teams, want 2", i+1, len(prepare.Teams))
		}

		teamRoster := make(map[uint64]bool, 8)
		for _, team := range prepare.Teams {
			if len(team.MemberIds) != 4 {
				t.Fatalf("client %d: team %d has %d players, want 4", i+1, team.TeamIndex, len(team.MemberIds))
			}
			for _, accountID := range team.MemberIds {
				if teamRoster[accountID] {
					t.Fatalf("client %d: account %d appears more than once in teams", i+1, accountID)
				}
				teamRoster[accountID] = true
			}
		}
		if len(teamRoster) != 8 {
			t.Fatalf("client %d: team roster contains %d unique accounts, want 8", i+1, len(teamRoster))
		}
		for accountID := range expectedRoster {
			if !teamRoster[accountID] {
				t.Fatalf("client %d: account %d missing from team roster", i+1, accountID)
			}
		}
	}
}


func TestClientHelloAndHeartbeatOverRawTCP(t *testing.T) {
	gw := gateway.NewGateway()

	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen for raw TCP handshake test: %v", err)
	}
	defer listener.Close()

	serverConnCh := make(chan net.Conn, 1)
	serverErrCh := make(chan error, 1)
	go func() {
		conn, acceptErr := listener.Accept()
		if acceptErr != nil {
			serverErrCh <- acceptErr
			return
		}
		serverConnCh <- conn
	}()

	clientConn, err := net.DialTimeout("tcp", listener.Addr().String(), 3*time.Second)
	if err != nil {
		t.Fatalf("dial raw TCP handshake test: %v", err)
	}
	defer clientConn.Close()

	var serverConn net.Conn
	select {
	case serverConn = <-serverConnCh:
	case acceptErr := <-serverErrCh:
		t.Fatalf("accept raw TCP handshake test: %v", acceptErr)
	case <-time.After(3 * time.Second):
		t.Fatal("timed out accepting raw TCP handshake test")
	}

	serverSession := session.NewTCPSession(serverConn, gw)
	go serverSession.Run()
	t.Cleanup(func() {
		serverSession.Close()
		_ = serverConn.Close()
	})

	writeCSTestEnvelope(t, clientConn, protocol.MessageId_ClientHello, &protocol.ClientHello{
		ClientVersion:   "1.62.2",
		ProtocolVersion: "1",
		DeviceId:        "ffnova-tcp-integration-test",
		Platform:        "test",
	})

	helloEnvelope := readCSTestEnvelope(t, clientConn)
	if got := protocol.MessageId(helloEnvelope.MessageId); got != protocol.MessageId_ServerHello {
		t.Fatalf("expected ServerHello after ClientHello, got message ID %d", got)
	}

	var hello protocol.ServerHello
	if err := proto.Unmarshal(helloEnvelope.Payload, &hello); err != nil {
		t.Fatalf("unmarshal ServerHello: %v", err)
	}
	if hello.ProtocolVersion != protocol.ProtocolVersion {
		t.Fatalf("protocol version = %d, want %d", hello.ProtocolVersion, protocol.ProtocolVersion)
	}
	if hello.SessionToken == "" {
		t.Fatal("ServerHello returned an empty guest session token")
	}
	if hello.ServerId != "ffnova-1.62.2" {
		t.Fatalf("server ID = %q, want %q", hello.ServerId, "ffnova-1.62.2")
	}
	if serverSession.Player().AccountID == 0 {
		t.Fatal("ClientHello did not initialize a guest account")
	}

	const sequence = uint32(77)
	const timestamp = uint64(1770000000123)
	writeCSTestEnvelope(t, clientConn, protocol.MessageId_Heartbeat, &protocol.Heartbeat{
		Timestamp: timestamp,
		Sequence:  sequence,
	})

	ackEnvelope := readCSTestEnvelope(t, clientConn)
	if got := protocol.MessageId(ackEnvelope.MessageId); got != protocol.MessageId_HeartbeatAck {
		t.Fatalf("expected HeartbeatAck, got message ID %d", got)
	}

	var ack protocol.HeartbeatAck
	if err := proto.Unmarshal(ackEnvelope.Payload, &ack); err != nil {
		t.Fatalf("unmarshal HeartbeatAck: %v", err)
	}
	if ack.OriginalTimestamp != timestamp {
		t.Fatalf("heartbeat timestamp echo = %d, want %d", ack.OriginalTimestamp, timestamp)
	}
	if ack.Sequence != sequence {
		t.Fatalf("heartbeat sequence = %d, want %d", ack.Sequence, sequence)
	}
	if ack.ServerTime == 0 {
		t.Fatal("HeartbeatAck did not include server time")
	}
}
