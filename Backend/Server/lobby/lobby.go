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
	m.mu.Lock()
	defer m.mu.Unlock()

	var lobby *Lobby

	if lobbyID != "" {
		lobby = m.lobbies[lobbyID]
		if lobby == nil {
			return nil, fmt.Errorf("lobby not found: %s", lobbyID)
		}
	} else if lobbyCode != "" {
		// Find by code
		for _, l := range m.lobbies {
			if l.code == lobbyCode {
				lobby = l
				break
			}
		}
		if lobby == nil {
			return nil, fmt.Errorf("lobby not found: %s", lobbyCode)
		}
	} else if createIfMissing {
		// Create new lobby
		lobby = m.createLobby(accountID, name, avatarID)
	} else {
		return nil, fmt.Errorf("no lobby specified")
	}

	// Check if already in lobby
	if _, exists := lobby.players[accountID]; exists {
		return lobby.ToProtocol(), nil
	}

	// Check capacity
	if len(lobby.players) >= lobby.maxPlayers {
		return nil, fmt.Errorf("lobby full")
	}

	// Add player
	isHost := (lobby.hostID == accountID)
	player := &LobbyPlayer{
		AccountID: accountID,
		Name:      name,
		AvatarID:  avatarID,
		IsHost:    isHost,
		Ready:     false,
		TeamIndex: 0,
	}

	lobby.players[accountID] = player

	// Broadcast update
	m.broadcastLobbyUpdate(lobby, "player_joined", player)

	return lobby.ToProtocol(), nil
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