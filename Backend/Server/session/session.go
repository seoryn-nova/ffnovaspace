package session

import (
	"context"
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"net"
	"sync"
	"sync/atomic"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/shared"

	"github.com/gorilla/websocket"
	"google.golang.org/protobuf/proto"
)

const (
	MaxMessageSize = 16 * 1024 * 1024 // 16 MB
	WriteTimeout   = 5 * time.Second
	ReadTimeout    = 60 * time.Second
)

var sessionCounter uint64

type Session struct {
	id           string
	conn         *websocket.Conn
	tcpConn      net.Conn
	gateway      shared.GatewayInterface
	ctx          context.Context
	cancel       context.CancelFunc
	writeChan    chan []byte
	mu           sync.Mutex
	closed       bool
	lastActivity int64
	player       *PlayerState
}

type PlayerState struct {
	AccountID uint64
	Name      string
	AvatarID  string
	SessionID string
	LobbyID   string
	MatchID   string
	IsInGame  bool
}

// NewSession creates a WebSocket session (diagnostic/compatibility transport).
func NewSession(conn *websocket.Conn, gw shared.GatewayInterface) *Session {
	if conn != nil {
		conn.SetReadLimit(MaxMessageSize)
	}
	return newSession(conn, nil, gw)
}

// NewTCPSession creates a raw TCP session using the same 4-byte big-endian
// length-prefixed protobuf Envelope framing used by the Unity client transport.
func NewTCPSession(conn net.Conn, gw shared.GatewayInterface) *Session {
	return newSession(nil, conn, gw)
}

func newSession(wsConn *websocket.Conn, tcpConn net.Conn, gw shared.GatewayInterface) *Session {
	ctx, cancel := context.WithCancel(context.Background())
	id := fmt.Sprintf("sess-%d", atomic.AddUint64(&sessionCounter, 1))
	s := &Session{
		id:        id,
		conn:      wsConn,
		tcpConn:   tcpConn,
		gateway:   gw,
		ctx:       ctx,
		cancel:    cancel,
		writeChan: make(chan []byte, 256),
		player:    &PlayerState{SessionID: id},
	}
	s.updateActivity()
	if gw != nil {
		gw.RegisterSession(id, s)
	}
	return s
}

func (s *Session) ID() string { return s.id }
func (s *Session) Player() *PlayerState { return s.player }

func (s *Session) LastActivity() time.Time {
	return time.Unix(0, atomic.LoadInt64(&s.lastActivity))
}

func (s *Session) updateActivity() {
	atomic.StoreInt64(&s.lastActivity, time.Now().UnixNano())
}

func (s *Session) Run() {
	go s.writeLoop()
	if s.tcpConn != nil {
		s.readTCPFrames()
		return
	}
	s.readWebSocketMessages()
}

func (s *Session) readWebSocketMessages() {
	if s.conn == nil {
		s.Close()
		return
	}
	for {
		select {
		case <-s.ctx.Done():
			return
		default:
			s.conn.SetReadDeadline(time.Now().Add(ReadTimeout))
			_, data, err := s.conn.ReadMessage()
			if err != nil {
				if websocket.IsUnexpectedCloseError(err, websocket.CloseGoingAway, websocket.CloseAbnormalClosure) {
					log.Printf("Session %s websocket read error: %v", s.id, err)
				}
				s.Close()
				return
			}
			s.updateActivity()
			s.handleMessage(data)
		}
	}
}

func (s *Session) readTCPFrames() {
	for {
		select {
		case <-s.ctx.Done():
			return
		default:
		}
		_ = s.tcpConn.SetReadDeadline(time.Now().Add(ReadTimeout))
		var header [4]byte
		if _, err := io.ReadFull(s.tcpConn, header[:]); err != nil {
			if s.ctx.Err() == nil {
				log.Printf("Session %s TCP read header failed: %v", s.id, err)
			}
			s.Close()
			return
		}
		length := binary.BigEndian.Uint32(header[:])
		if length == 0 || length > MaxMessageSize {
			log.Printf("Session %s rejected invalid TCP frame length %d", s.id, length)
			s.Close()
			return
		}
		frame := make([]byte, 4+int(length))
		copy(frame[:4], header[:])
		if _, err := io.ReadFull(s.tcpConn, frame[4:]); err != nil {
			if s.ctx.Err() == nil {
				log.Printf("Session %s TCP read payload failed: %v", s.id, err)
			}
			s.Close()
			return
		}
		s.updateActivity()
		s.handleMessage(frame)
	}
}

func (s *Session) writeLoop() {
	for {
		select {
		case <-s.ctx.Done():
			return
		case data := <-s.writeChan:
			if s.tcpConn != nil {
				_ = s.tcpConn.SetWriteDeadline(time.Now().Add(WriteTimeout))
				if err := writeAll(s.tcpConn, data); err != nil {
					log.Printf("Session %s TCP write error: %v", s.id, err)
					s.Close()
					return
				}
				continue
			}
			if s.conn != nil {
				_ = s.conn.SetWriteDeadline(time.Now().Add(WriteTimeout))
				if err := s.conn.WriteMessage(websocket.BinaryMessage, data); err != nil {
					log.Printf("Session %s websocket write error: %v", s.id, err)
					s.Close()
					return
				}
			}
		}
	}
}

func writeAll(conn net.Conn, data []byte) error {
	for len(data) > 0 {
		n, err := conn.Write(data)
		if err != nil {
			return err
		}
		if n == 0 {
			return io.ErrShortWrite
		}
		data = data[n:]
	}
	return nil
}

func (s *Session) handleMessage(data []byte) {
	if len(data) < 4 {
		log.Printf("Session %s: message too short", s.id)
		return
	}
	length := binary.BigEndian.Uint32(data[:4])
	if length == 0 || length > MaxMessageSize || uint32(len(data)) < 4+length {
		log.Printf("Session %s: invalid/incomplete message length %d (frame %d)", s.id, length, len(data))
		return
	}
	var envelope protocol.Envelope
	if err := proto.Unmarshal(data[4:4+length], &envelope); err != nil {
		log.Printf("Session %s: failed to unmarshal envelope: %v", s.id, err)
		return
	}
	if s.gateway == nil {
		log.Printf("Session %s: gateway unavailable", s.id)
		return
	}
	s.gateway.HandleMessage(s.id, protocol.MessageId(envelope.MessageId), envelope.Payload)
}

func (s *Session) Send(msgID protocol.MessageId, pb proto.Message) {
	data, err := proto.Marshal(pb)
	if err != nil {
		log.Printf("Session %s: marshal error: %v", s.id, err)
		return
	}
	envelopeData, err := proto.Marshal(&protocol.Envelope{MessageId: uint32(msgID), Payload: data})
	if err != nil {
		log.Printf("Session %s: envelope marshal error: %v", s.id, err)
		return
	}
	framed := make([]byte, 4+len(envelopeData))
	binary.BigEndian.PutUint32(framed[:4], uint32(len(envelopeData)))
	copy(framed[4:], envelopeData)
	s.enqueue(framed)
}

func (s *Session) SendRaw(data []byte) { s.enqueue(data) }

func (s *Session) enqueue(data []byte) {
	select {
	case <-s.ctx.Done():
		return
	case s.writeChan <- data:
	case <-time.After(WriteTimeout):
		log.Printf("Session %s: write queue timeout", s.id)
		s.Close()
	}
}

func (s *Session) Close() {
	s.mu.Lock()
	if s.closed {
		s.mu.Unlock()
		return
	}
	s.closed = true
	s.mu.Unlock()

	s.cancel()
	// Do not close writeChan: Send may be racing with Close and a send to a
	// closed channel would panic. The writer exits through the cancelled context.
	if s.conn != nil {
		_ = s.conn.Close()
	}
	if s.tcpConn != nil {
		_ = s.tcpConn.Close()
	}
	if s.gateway != nil {
		s.gateway.HandleDisconnect(s.id)
	}
}

func (s *Session) IsClosed() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.closed
}
