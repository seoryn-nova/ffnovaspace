package lobby

import (
	"fmt"
	"log"
	"sync"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/shared"

	"github.com/google/uuid"
)

type Manager struct {
	mu      sync.RWMutex
	lobbies map[string]*Lobby
	gateway shared.GatewayInterface
}

type Lobby struct {
	mu           sync.RWMutex
	id           string
	code         string
	name         string
	hostID       uint64
	players      map[uint64]*LobbyPlayer // accountID -> player
	maxPlayers   int
	gameMode     string
	mapID        string
	matchStarted bool
	createdAt    time.Time
}

type LobbyPlayer struct {
	AccountID uint64
	Name      string
	AvatarID  string
	IsHost    bool
	Ready     bool
	TeamIndex int32
}

func NewManager() *Manager {
	return &Manager{
		lobbies: make(map[string]*Lobby),
	}
}

func (m *Manager) SetGateway(gw shared.GatewayInterface) {
	m.gateway = gw
}

func (m *Manager) JoinLobby(accountID uint64, name, lobbyCode, lobbyID string, createIfMissing bool, avatarID string) (*protocol.LobbyState, error) {
	// The manager mutex protects only the lobby map. Never hold it while
	// broadcasting: Gateway.BroadcastToLobby calls GetLobby and re-enters
	// this manager, which would deadlock if the map lock stayed held.
	m.mu.Lock()
	var target *Lobby
	if lobbyID != "" {
		target = m.lobbies[lobbyID]
		if target == nil {
			m.mu.Unlock()
			return nil, fmt.Errorf("lobby not found: %s", lobbyID)
		}
	} else if lobbyCode != "" {
		for _, candidate := range m.lobbies {
			if candidate.code == lobbyCode {
				target = candidate
				break
			}
		}
		if target == nil {
			m.mu.Unlock()
			return nil, fmt.Errorf("lobby not found: %s", lobbyCode)
		}
	} else if createIfMissing {
		target = m.createLobby(accountID, name, avatarID)
	} else {
		m.mu.Unlock()
		return nil, fmt.Errorf("no lobby specified")
	}
	m.mu.Unlock()

	target.mu.Lock()
	if _, exists := target.players[accountID]; exists {
		state := target.ToProtocolLocked()
		target.mu.Unlock()
		return state, nil
	}
	if len(target.players) >= target.maxPlayers {
		target.mu.Unlock()
		return nil, fmt.Errorf("lobby full")
	}

	player := &LobbyPlayer{
		AccountID: accountID,
		Name:      name,
		AvatarID:  avatarID,
		IsHost:    target.hostID == accountID,
		Ready:     false,
		TeamIndex: 0,
	}
	target.players[accountID] = player
	target.mu.Unlock()

	// Broadcast only after releasing both manager and lobby locks.
	m.broadcastLobbyUpdate(target, "player_joined", player)
	return target.ToProtocol(), nil
}

func (m *Manager) LeaveLobby(accountID uint64, lobbyID, reason string) {
	m.mu.Lock()
	lobby := m.lobbies[lobbyID]
	m.mu.Unlock()

	if lobby == nil {
		return
	}

	lobby.mu.Lock()
	player := lobby.players[accountID]
	delete(lobby.players, accountID)
	wasHost := (lobby.hostID == accountID)
	playerCount := len(lobby.players)
	lobby.mu.Unlock()

	if player != nil {
		m.broadcastLobbyUpdate(lobby, "player_left", player)
	}

	// Handle host migration
	if wasHost && playerCount > 0 {
		lobby.mu.Lock()
		for _, p := range lobby.players {
			p.IsHost = true
			lobby.hostID = p.AccountID
			break
		}
		lobby.mu.Unlock()
		m.broadcastLobbyUpdate(lobby, "host_changed", nil)
	}

	// Clean up empty lobby
	if playerCount == 0 {
		m.mu.Lock()
		delete(m.lobbies, lobbyID)
		m.mu.Unlock()
		log.Printf("Lobby %s removed (empty)", lobbyID)
	}
}

func (m *Manager) GetLobby(lobbyID string) *protocol.LobbyState {
	m.mu.RLock()
	defer m.mu.RUnlock()

	if lobby, ok := m.lobbies[lobbyID]; ok {
		return lobby.ToProtocol()
	}
	return nil
}

func (m *Manager) GetLobbyInternal(lobbyID string) *Lobby {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.lobbies[lobbyID]
}

func (m *Manager) createLobby(hostID uint64, name, avatarID string) *Lobby {
	id := uuid.New().String()
	code := generateLobbyCode()

	lobby := &Lobby{
		id:         id,
		code:       code,
		name:       name,
		hostID:     hostID,
		players:    make(map[uint64]*LobbyPlayer),
		maxPlayers: 50,
		gameMode:   "battle_royale",
		mapID:      "paradise",
		createdAt:  time.Now(),
	}

	m.lobbies[id] = lobby
	log.Printf("Lobby created: %s (%s) by %d", id, code, hostID)

	return lobby
}

func (m *Manager) broadcastLobbyUpdate(lobby *Lobby, eventType string, affectedPlayer *LobbyPlayer) {
	if m.gateway == nil {
		return
	}

	state := lobby.ToProtocol()
	var affected *protocol.LobbyPlayer
	if affectedPlayer != nil {
		affected = affectedPlayer.ToProtocol()
	}

	update := &protocol.LobbyStateUpdate{
		State:           state,
		EventType:       eventType,
		AffectedPlayer:  affected,
	}

	m.gateway.BroadcastToLobby(lobby.id, protocol.MessageId_LobbyStateUpdate, update)
}

func (l *Lobby) ToProtocol() *protocol.LobbyState {
	l.mu.RLock()
	defer l.mu.RUnlock()
	return l.ToProtocolLocked()
}

// ToProtocolLocked must only be called while l.mu is already held.
func (l *Lobby) ToProtocolLocked() *protocol.LobbyState {
	players := make([]*protocol.LobbyPlayer, 0, len(l.players))
	var host *protocol.LobbyPlayer

	for _, p := range l.players {
		pp := p.ToProtocol()
		players = append(players, pp)
		if p.IsHost {
			host = pp
		}
	}

	return &protocol.LobbyState{
		LobbyId:      l.id,
		LobbyName:    l.name,
		LobbyCode:    l.code,
		Host:         host,
		Players:      players,
		MaxPlayers:   int32(l.maxPlayers),
		MatchStarted: l.matchStarted,
		GameMode:     l.gameMode,
		MapId:        l.mapID,
	}
}

func (l *Lobby) SetGameMode(mode string) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.gameMode = mode
}

func (l *Lobby) SetMap(mapID string) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.mapID = mapID
}

func (l *Lobby) SetMaxPlayers(max int) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.maxPlayers = max
}

func (l *Lobby) StartMatch() {
	l.mu.Lock()
	l.matchStarted = true
	l.mu.Unlock()
}

func (p *LobbyPlayer) ToProtocol() *protocol.LobbyPlayer {
	return &protocol.LobbyPlayer{
		AccountId: p.AccountID,
		Name:      p.Name,
		AvatarId:  p.AvatarID,
		IsHost:    p.IsHost,
		Ready:     p.Ready,
		TeamIndex: p.TeamIndex,
	}
}

func (p *LobbyPlayer) SetReady(ready bool) {
	p.Ready = ready
}

func (p *LobbyPlayer) SetTeamIndex(index int32) {
	p.TeamIndex = index
}

func generateLobbyCode() string {
	return fmt.Sprintf("%06d", time.Now().UnixNano()%1000000)
}