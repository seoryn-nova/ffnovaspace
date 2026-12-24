package gateway

import (
	"crypto/rand"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"log"
	"sync"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/lobby"
	"ffnova/backend/server/matchmaking"
	"ffnova/backend/server/session"

	"google.golang.org/protobuf/proto"
)

type Gateway struct {
	mu            sync.RWMutex
	lobbyMgr      *lobby.Manager
	matchmakingMgr *matchmaking.Manager
	sessions      map[string]*session.Session // sessionID -> session
	players       map[uint64]*session.Session // accountID -> session
}

func NewGateway() *Gateway {
	return &Gateway{
		sessions: make(map[string]*session.Session),
		players:  make(map[uint64]*session.Session),
	}
}

// RegisterSession makes a newly accepted transport session routable before
// its first ClientHello arrives. HandleMessage needs this map entry to dispatch
// ClientHello, so registration cannot be deferred until inside that handler.
func (g *Gateway) RegisterSession(sessionID string, candidate interface{}) {
	sess, ok := candidate.(*session.Session)
	if !ok || sess == nil || sessionID == "" {
		return
	}
	g.mu.Lock()
	g.sessions[sessionID] = sess
	g.mu.Unlock()
}


func (g *Gateway) SetLobbyManager(mgr *lobby.Manager) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.lobbyMgr = mgr
}

func (g *Gateway) SetMatchmakingManager(mgr *matchmaking.Manager) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.matchmakingMgr = mgr
}

func (g *Gateway) HandleMessage(sessionID string, msgID protocol.MessageId, payload []byte) {
	g.mu.RLock()
	sess, ok := g.sessions[sessionID]
	g.mu.RUnlock()

	if !ok {
		log.Printf("Gateway: session %s not found for message %d", sessionID, msgID)
		return
	}

	// ClientHello is the only message permitted before a guest session is
	// established. Repeated handshakes must not rotate identities or leak stale
	// account-to-session mappings.
	if msgID == protocol.MessageId_ClientHello {
		if sess.Player().AccountID != 0 {
			g.sendError(sess, protocol.ErrorCode_AuthenticationFailed, "Session is already initialized", "duplicate_client_hello")
			return
		}
		g.handleClientHello(sess, payload)
		return
	}
	if sess.Player().AccountID == 0 {
		g.sendError(sess, protocol.ErrorCode_AuthenticationFailed, "ClientHello is required before session operations", "hello_required")
		return
	}

	switch msgID {
	case protocol.MessageId_TestSessionRequest:
		g.handleTestSession(sess, payload)
	case protocol.MessageId_JoinLobbyRequest:
		g.handleJoinLobby(sess, payload)
	case protocol.MessageId_LeaveLobbyRequest:
		g.handleLeaveLobby(sess, payload)
	case protocol.MessageId_MatchmakingRequest:
		g.handleMatchmaking(sess, payload)
	case protocol.MessageId_Heartbeat:
		g.handleHeartbeat(sess, payload)
	default:
		log.Printf("Gateway: unknown message ID %d from session %s", msgID, sessionID)
		g.sendError(sess, protocol.ErrorCode_Unknown, "Unknown message type", "")
	}
}

func (g *Gateway) HandleDisconnect(sessionID string) {
	g.mu.RLock()
	sess, ok := g.sessions[sessionID]
	g.mu.RUnlock()

	if !ok {
		return
	}

	player := sess.Player()

	// Leave lobby if in one
	if player.LobbyID != "" {
		g.mu.RLock()
		lm := g.lobbyMgr
		g.mu.RUnlock()
		if lm != nil {
			lm.LeaveLobby(player.AccountID, player.LobbyID, "disconnected")
		}
	}

	// Leave matchmaking queue if in one
	if player.MatchID != "" {
		g.mu.RLock()
		mm := g.matchmakingMgr
		g.mu.RUnlock()
		if mm != nil {
			mm.LeaveQueue(player.AccountID)
		}
	}

	// Clean up mappings
	g.mu.Lock()
	delete(g.sessions, sessionID)
	if player.AccountID != 0 {
		delete(g.players, player.AccountID)
	}
	g.mu.Unlock()

	log.Printf("Gateway: session %s disconnected (account: %d)", sessionID, player.AccountID)
}

func (g *Gateway) handleClientHello(sess *session.Session, payload []byte) {
	var req protocol.ClientHello
	if err := proto.Unmarshal(payload, &req); err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Invalid ClientHello", "unmarshal")
		return
	}

	log.Printf("Gateway: ClientHello from %s - version: %s, device: %s", sess.ID(), req.ClientVersion, req.DeviceId)

	// Issue unpredictable per-connection credentials. This is still an
	// anonymous guest handshake, not a substitute for account authentication.
	sessionToken, err := generateSessionToken()
	if err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Could not create session credentials", "random_token")
		return
	}
	accountID, err := generateAccountID()
	if err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Could not create guest account", "random_account")
		return
	}

	// Register session
	player := sess.Player()
	player.AccountID = accountID
	player.SessionID = sess.ID()

	g.mu.Lock()
	g.sessions[sess.ID()] = sess
	g.players[player.AccountID] = sess
	g.mu.Unlock()

	// Send ServerHello
	resp := &protocol.ServerHello{
		ProtocolVersion:    protocol.ProtocolVersion,
		SessionToken:       sessionToken,
		ServerTime:         uint64(time.Now().UnixMilli()),
		ServerCapabilities: 0,
		ServerId:           "ffnova-1.62.2",
	}
	sess.Send(protocol.MessageId_ServerHello, resp)
}

func (g *Gateway) handleTestSession(sess *session.Session, payload []byte) {
	var req protocol.TestSessionRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Invalid TestSessionRequest", "unmarshal")
		return
	}

	resp := &protocol.TestSessionResponse{
		Success:  true,
		SessionId: sess.ID(),
		Config: map[string]string{
			"server_version": "1.62.2",
			"protocol":       "1",
		},
	}
	sess.Send(protocol.MessageId_TestSessionResponse, resp)
}

func (g *Gateway) handleJoinLobby(sess *session.Session, payload []byte) {
	var req protocol.JoinLobbyRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Invalid JoinLobbyRequest", "unmarshal")
		return
	}

	player := sess.Player()
	if player.AccountID == 0 {
		g.sendError(sess, protocol.ErrorCode_AuthenticationFailed, "Not authenticated", "no_account")
		return
	}

	g.mu.RLock()
	lm := g.lobbyMgr
	g.mu.RUnlock()

	if lm == nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Lobby system unavailable", "no_lobby_mgr")
		return
	}

	lobbyState, err := lm.JoinLobby(player.AccountID, player.Name, req.LobbyCode, req.LobbyId, req.CreateIfMissing, req.AvatarId)
	if err != nil {
		resp := &protocol.JoinLobbyResponse{
			Success:      false,
			ErrorMessage: err.Error(),
		}
		sess.Send(protocol.MessageId_JoinLobbyResponse, resp)
		return
	}

	// Update player state
	player.LobbyID = lobbyState.LobbyId

	resp := &protocol.JoinLobbyResponse{
		Success:   true,
		LobbyId:   lobbyState.LobbyId,
		LobbyState: lobbyState,
	}
	sess.Send(protocol.MessageId_JoinLobbyResponse, resp)
}

func (g *Gateway) handleLeaveLobby(sess *session.Session, payload []byte) {
	var req protocol.LeaveLobbyRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Invalid LeaveLobbyRequest", "unmarshal")
		return
	}

	player := sess.Player()
	if player.LobbyID == "" {
		return // Not in a lobby
	}

	g.mu.RLock()
	lm := g.lobbyMgr
	g.mu.RUnlock()

	if lm != nil {
		lm.LeaveLobby(player.AccountID, player.LobbyID, req.Reason)
	}

	player.LobbyID = ""
}

func (g *Gateway) handleMatchmaking(sess *session.Session, payload []byte) {
	var req protocol.MatchmakingRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Invalid MatchmakingRequest", "unmarshal")
		return
	}

	player := sess.Player()
	if player.AccountID == 0 {
		g.sendError(sess, protocol.ErrorCode_AuthenticationFailed, "Not authenticated", "no_account")
		return
	}

	g.mu.RLock()
	mm := g.matchmakingMgr
	g.mu.RUnlock()

	if mm == nil {
		g.sendError(sess, protocol.ErrorCode_InternalServerError, "Matchmaking system unavailable", "no_mm_mgr")
		return
	}

	_, err := mm.JoinQueue(player.AccountID, player.Name, req.GameMode, req.PreferredMap, int(req.PartySize), int(req.MinPlayers), &sessionAdapter{sess})
	if err != nil {
		sess.Send(protocol.MessageId_MatchmakingResponse, &protocol.MatchmakingResponse{
			Success:      false,
			ErrorMessage: err.Error(),
		})
		return
	}

	// Queue insertion is synchronous. Return one authoritative response instead
	// of racing a goroutine's error response against an unconditional success.
	position := mm.QueuePosition(req.GameMode, player.AccountID)
	sess.Send(protocol.MessageId_MatchmakingResponse, &protocol.MatchmakingResponse{
		Success:              true,
		EstimatedWaitSeconds: 30,
		QueuePosition:        int32(position),
	})
}

func (g *Gateway) handleHeartbeat(sess *session.Session, payload []byte) {
	var req protocol.Heartbeat
	if err := proto.Unmarshal(payload, &req); err != nil {
		return
	}

	resp := &protocol.HeartbeatAck{
		OriginalTimestamp: req.Timestamp,
		Sequence:          req.Sequence,
		ServerTime:        uint64(time.Now().UnixMilli()),
	}
	sess.Send(protocol.MessageId_HeartbeatAck, resp)
}

func (g *Gateway) sendError(sess *session.Session, code protocol.ErrorCode, message, context string) {
	resp := &protocol.ErrorResponse{
		ErrorCode: int32(code),
		Message:   message,
		Fatal:     code == protocol.ErrorCode_InternalServerError,
		Context:   context,
	}
	sess.Send(protocol.MessageId_ErrorResponse, resp)
}

func (g *Gateway) BroadcastToLobby(lobbyID string, msgID protocol.MessageId, pb interface{}) {
	g.mu.RLock()
	defer g.mu.RUnlock()

	if g.lobbyMgr == nil {
		return
	}

	lobbyState := g.lobbyMgr.GetLobby(lobbyID)
	if lobbyState == nil {
		return
	}

	for _, player := range lobbyState.Players {
		if sess, ok := g.players[player.AccountId]; ok && !sess.IsClosed() {
			if msg, ok := pb.(proto.Message); ok {
				sess.Send(msgID, msg)
			}
		}
	}
}

func (g *Gateway) SendToPlayer(accountID uint64, msgID protocol.MessageId, pb interface{}) {
	g.mu.RLock()
	sess, ok := g.players[accountID]
	g.mu.RUnlock()

	if ok && !sess.IsClosed() {
		if msg, ok := pb.(proto.Message); ok {
			sess.Send(msgID, msg)
		}
	}
}

func generateSessionToken() (string, error) {
	var token [32]byte
	if _, err := rand.Read(token[:]); err != nil {
		return "", fmt.Errorf("generate session token: %w", err)
	}
	return hex.EncodeToString(token[:]), nil
}

func generateAccountID() (uint64, error) {
	for {
		var raw [8]byte
		if _, err := rand.Read(raw[:]); err != nil {
			return 0, fmt.Errorf("generate guest account ID: %w", err)
		}
		id := binary.BigEndian.Uint64(raw[:])
		if id != 0 {
			return id, nil
		}
	}
}

// sessionAdapter adapts *session.Session to the interface expected by matchmaking
type sessionAdapter struct {
	*session.Session
}

func (a *sessionAdapter) Send(msgID protocol.MessageId, pb interface{}) {
	if msg, ok := pb.(proto.Message); ok {
		a.Session.Send(msgID, msg)
	}
}

func (a *sessionAdapter) SetMatchID(matchID string) {
	a.Session.Player().MatchID = matchID
}

func (a *sessionAdapter) SetLobbyID(lobbyID string) {
	a.Session.Player().LobbyID = lobbyID
}