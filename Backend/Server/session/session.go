package session

import (
	"context"
	"encoding/binary"
	"fmt"
	"log"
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
	gateway      shared.GatewayInterface
	ctx          context.Context
	cancel       context.CancelFunc
	writeChan    chan []byte
	mu           sync.Mutex
	closed       bool
	lastActivity int64 // unix nano
	player       *PlayerState
}

type PlayerState struct {
	AccountID  uint64
	Name       string
	AvatarID   string
	SessionID  string
	LobbyID    string
	MatchID    string
	IsInGame   bool
}

func NewSession(conn *websocket.Conn, gw shared.GatewayInterface) *Session {
	ctx, cancel := context.WithCancel(context.Background())
	id := fmt.Sprintf("sess-%d", atomic.AddUint64(&sessionCounter, 1))

	s := &Session{
		id:        id,
		conn:      conn,
		gateway:   gw,
		ctx:       ctx,
		cancel:    cancel,
		writeChan: make(chan []byte, 256),
		player:    &PlayerState{SessionID: id},
	}
	s.updateActivity()

	conn.SetReadLimit(MaxMessageSize)

	return s
}

func (s *Session) ID() string {
	return s.id
}

func (s *Session) Player() *PlayerState {
	return s.player
}

func (s *Session) LastActivity() time.Time {
	return time.Unix(0, atomic.LoadInt64(&s.lastActivity))
}

func (s *Session) updateActivity() {
	atomic.StoreInt64(&s.lastActivity, time.Now().UnixNano())
}

func (s *Session) Run() {
	// Start write loop
	go s.writeLoop()

	// Read loop
	for {
		select {
		case <-s.ctx.Done():
			return
		default:
			s.conn.SetReadDeadline(time.Now().Add(ReadTimeout))
			_, data, err := s.conn.ReadMessage()
			if err != nil {
				if websocket.IsUnexpectedCloseError(err, websocket.CloseGoingAway, websocket.CloseAbnormalClosure) {
					log.Printf("Session %s read error: %v", s.id, err)
				}
				s.Close()
				return
			}

			s.updateActivity()
			s.handleMessage(data)
		}
	}
}

func (s *Session) writeLoop() {
	for {
		select {
		case <-s.ctx.Done():
			return
		case data, ok := <-s.writeChan:
			if !ok {
				return
			}
			s.conn.SetWriteDeadline(time.Now().Add(WriteTimeout))
			if err := s.conn.WriteMessage(websocket.BinaryMessage, data); err != nil {
				log.Printf("Session %s write error: %v", s.id, err)
				s.Close()
				return
			}
		}
	}
}

func (s *Session) handleMessage(data []byte) {
	if len(data) < 4 {
		log.Printf("Session %s: message too short", s.id)
		return
	}

	// Parse length-prefixed message
	length := binary.BigEndian.Uint32(data[:4])
	if uint32(len(data)) < 4+length {
		log.Printf("Session %s: incomplete message (need %d, got %d)", s.id, 4+length, len(data))
		return
	}

	payload := data[4 : 4+length]

	// Parse envelope
	var envelope protocol.Envelope
	if err := proto.Unmarshal(payload, &envelope); err != nil {
		log.Printf("Session %s: failed to unmarshal envelope: %v", s.id, err)
		return
	}

	// Route to gateway
	s.gateway.HandleMessage(s.id, protocol.MessageId(envelope.MessageId), envelope.Payload)
}

func (s *Session) Send(msgID protocol.MessageId, pb proto.Message) {
	data, err := proto.Marshal(pb)
	if err != nil {
		log.Printf("Session %s: marshal error: %v", s.id, err)
		return
	}

	envelope := &protocol.Envelope{
		MessageId: uint32(msgID),
		Payload:   data,
	}

	envelopeData, err := proto.Marshal(envelope)
	if err != nil {
		log.Printf("Session %s: envelope marshal error: %v", s.id, err)
		return
	}

	// Frame with length prefix
	framed := make([]byte, 4+len(envelopeData))
	binary.BigEndian.PutUint32(framed[:4], uint32(len(envelopeData)))
	copy(framed[4:], envelopeData)

	select {
	case s.writeChan <- framed:
	case <-s.ctx.Done():
	case <-time.After(WriteTimeout):
		log.Printf("Session %s: write timeout", s.id)
		s.Close()
	}
}

func (s *Session) SendRaw(data []byte) {
	select {
	case s.writeChan <- data:
	case <-s.ctx.Done():
	case <-time.After(WriteTimeout):
		log.Printf("Session %s: write timeout", s.id)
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
	close(s.writeChan)
	s.conn.Close()

	// Notify gateway of disconnect
	s.gateway.HandleDisconnect(s.id)
}

func (s *Session) IsClosed() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.closed
}