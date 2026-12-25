package session

import (
	"encoding/binary"
	"io"
	"net"
	"testing"
	"time"

	"ffnova/backend/protocol"

	"google.golang.org/protobuf/proto"
)

type tcpTestGateway struct {
	registered   chan *Session
	received     chan protocol.MessageId
	disconnected chan string
}

func newTCPTestGateway() *tcpTestGateway {
	return &tcpTestGateway{
		registered:   make(chan *Session, 1),
		received:     make(chan protocol.MessageId, 1),
		disconnected: make(chan string, 1),
	}
}

func (g *tcpTestGateway) RegisterSession(_ string, candidate interface{}) {
	if sess, ok := candidate.(*Session); ok {
		g.registered <- sess
	}
}

func (g *tcpTestGateway) BroadcastToLobby(string, protocol.MessageId, interface{}) {}
func (g *tcpTestGateway) SendToPlayer(uint64, protocol.MessageId, interface{}) {}

func (g *tcpTestGateway) HandleMessage(sessionID string, messageID protocol.MessageId, payload []byte) {
	g.received <- messageID
	if sess := <-g.registered; sess != nil {
		var request protocol.TestSessionRequest
		if err := proto.Unmarshal(payload, &request); err == nil {
			sess.Send(protocol.MessageId_TestSessionResponse, &protocol.TestSessionResponse{
				Success:   true,
				SessionId: sessionID,
				Config:    map[string]string{"transport": "tcp"},
			})
		}
	}
}

func (g *tcpTestGateway) HandleDisconnect(sessionID string) {
	g.disconnected <- sessionID
}

func writeTCPTestFrame(t *testing.T, conn net.Conn, messageID protocol.MessageId, message proto.Message) {
	t.Helper()
	payload, err := proto.Marshal(message)
	if err != nil {
		t.Fatal(err)
	}
	envelope, err := proto.Marshal(&protocol.Envelope{
		MessageId: uint32(messageID),
		Payload:   payload,
	})
	if err != nil {
		t.Fatal(err)
	}
	frame := make([]byte, 4+len(envelope))
	binary.BigEndian.PutUint32(frame[:4], uint32(len(envelope)))
	copy(frame[4:], envelope)
	if _, err := conn.Write(frame); err != nil {
		t.Fatal(err)
	}
}

func readTCPTestFrame(t *testing.T, conn net.Conn) (*protocol.Envelope, error) {
	t.Helper()
	var header [4]byte
	if _, err := io.ReadFull(conn, header[:]); err != nil {
		return nil, err
	}
	length := binary.BigEndian.Uint32(header[:])
	if length == 0 || length > MaxMessageSize {
		t.Fatalf("invalid response frame length %d", length)
	}
	body := make([]byte, int(length))
	if _, err := io.ReadFull(conn, body); err != nil {
		return nil, err
	}
	var envelope protocol.Envelope
	if err := proto.Unmarshal(body, &envelope); err != nil {
		return nil, err
	}
	return &envelope, nil
}

func TestTCPSessionReadsAndWritesLengthPrefixedProtobufFrames(t *testing.T) {
	serverConn, clientConn := net.Pipe()
	gateway := newTCPTestGateway()
	sess := NewTCPSession(serverConn, gateway)

	runDone := make(chan struct{})
	go func() {
		sess.Run()
		close(runDone)
	}()

	writeTCPTestFrame(t, clientConn, protocol.MessageId_TestSessionRequest, &protocol.TestSessionRequest{
		SessionType: "integration",
		Metadata:    map[string]string{"client": "test"},
	})

	select {
	case got := <-gateway.received:
		if got != protocol.MessageId_TestSessionRequest {
			t.Fatalf("received message id %d, want %d", got, protocol.MessageId_TestSessionRequest)
		}
	case <-time.After(2 * time.Second):
		t.Fatal("gateway did not receive the TCP request")
	}

	_ = clientConn.SetReadDeadline(time.Now().Add(2 * time.Second))
	envelope, err := readTCPTestFrame(t, clientConn)
	if err != nil {
		t.Fatalf("read TCP response: %v", err)
	}
	if envelope.MessageId != uint32(protocol.MessageId_TestSessionResponse) {
		t.Fatalf("response message id %d, want %d", envelope.MessageId, protocol.MessageId_TestSessionResponse)
	}
	var response protocol.TestSessionResponse
	if err := proto.Unmarshal(envelope.Payload, &response); err != nil {
		t.Fatal(err)
	}
	if !response.Success || response.SessionId != sess.ID() || response.Config["transport"] != "tcp" {
		t.Fatalf("unexpected TCP response: %+v", &response)
	}

	if err := clientConn.Close(); err != nil {
		t.Fatal(err)
	}
	select {
	case disconnected := <-gateway.disconnected:
		if disconnected != sess.ID() {
			t.Fatalf("disconnect id %q, want %q", disconnected, sess.ID())
		}
	case <-time.After(2 * time.Second):
		t.Fatal("gateway did not receive disconnect notification")
	}
	select {
	case <-runDone:
	case <-time.After(2 * time.Second):
		t.Fatal("TCP session did not stop after peer disconnect")
	}
}
