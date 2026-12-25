package gateway

import (
	"net"
	"testing"

	"ffnova/backend/protocol"
	"ffnova/backend/server/session"
	"google.golang.org/protobuf/proto"
)

func newGatewayTestSession(t *testing.T, gw *Gateway) *session.Session {
	t.Helper()
	serverConn, clientConn := net.Pipe()
	t.Cleanup(func() { _ = clientConn.Close() })
	sess := session.NewTCPSession(serverConn, gw)
	t.Cleanup(sess.Close)
	return sess
}

func TestGatewayRejectsOperationsBeforeClientHello(t *testing.T) {
	gw := NewGateway()
	sess := newGatewayTestSession(t, gw)

	payload, err := proto.Marshal(&protocol.TestSessionRequest{})
	if err != nil {
		t.Fatalf("marshal TestSessionRequest: %v", err)
	}
	gw.HandleMessage(sess.ID(), protocol.MessageId_TestSessionRequest, payload)

	if sess.Player().AccountID != 0 {
		t.Fatalf("pre-authentication message created account %d", sess.Player().AccountID)
	}
	if len(gw.players) != 0 {
		t.Fatalf("pre-authentication message registered %d players, want zero", len(gw.players))
	}
}

func TestGatewayRejectsDuplicateClientHelloWithoutRotatingIdentity(t *testing.T) {
	gw := NewGateway()
	sess := newGatewayTestSession(t, gw)

	payload, err := proto.Marshal(&protocol.ClientHello{
		ClientVersion:   "1.62.2",
		ProtocolVersion: "1",
		DeviceId:        "gateway-test-device",
		Platform:        "android",
	})
	if err != nil {
		t.Fatalf("marshal ClientHello: %v", err)
	}

	gw.HandleMessage(sess.ID(), protocol.MessageId_ClientHello, payload)
	firstAccountID := sess.Player().AccountID
	if firstAccountID == 0 {
		t.Fatal("first ClientHello did not initialize the session")
	}
	if len(gw.players) != 1 {
		t.Fatalf("after first ClientHello players=%d, want one", len(gw.players))
	}

	gw.HandleMessage(sess.ID(), protocol.MessageId_ClientHello, payload)
	if got := sess.Player().AccountID; got != firstAccountID {
		t.Fatalf("duplicate ClientHello changed account ID from %d to %d", firstAccountID, got)
	}
	if len(gw.players) != 1 {
		t.Fatalf("after duplicate ClientHello players=%d, want one", len(gw.players))
	}
}
