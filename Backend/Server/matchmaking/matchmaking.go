package matchmaking

import (
	"log"
	"sync"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/lobby"
	"ffnova/backend/server/shared"

	"github.com/google/uuid"
)

type Manager struct {
	mu       sync.RWMutex
	queues   map[string]*Queue // gameMode -> queue
	lobbyMgr *lobby.Manager
	gateway  shared.GatewayInterface
}

type Queue struct {
	gameMode     string
	waiting      []*QueueEntry
	mu           sync.Mutex
	minPlayers   int
	maxPlayers   int
}

type QueueEntry struct {
	AccountID    uint64
	Name         string
	GameMode     string
	PreferredMap string
	PartySize    int
	MinPlayers   int
	Session      interface {
		Send(msgID protocol.MessageId, pb interface{})
		IsClosed() bool
	}
	JoinedAt time.Time
}

func NewManager() *Manager {
	return &Manager{
		queues: make(map[string]*Queue),
	}
}

func (m *Manager) SetLobbyManager(lm *lobby.Manager) {
	m.lobbyMgr = lm
}

func (m *Manager) SetGateway(gw shared.GatewayInterface) {
	m.gateway = gw
}

func (m *Manager) JoinQueue(accountID uint64, name, gameMode, preferredMap string, partySize, minPlayers int, sess interface {
	Send(msgID protocol.MessageId, pb interface{})
	IsClosed() bool
}) (string, error) {
	m.mu.Lock()
	queue, ok := m.queues[gameMode]
	if !ok {
		queue = &Queue{
			gameMode:   gameMode,
			waiting:    make([]*QueueEntry, 0),
			minPlayers: minPlayers,
			maxPlayers: 50,
		}
		m.queues[gameMode] = queue
	}
	m.mu.Unlock()

	entry := &QueueEntry{
		AccountID:    accountID,
		Name:         name,
		GameMode:     gameMode,
		PreferredMap: preferredMap,
		PartySize:    partySize,
		MinPlayers:   minPlayers,
		Session:      sess,
		JoinedAt:     time.Now(),
	}

	queue.mu.Lock()
	queue.waiting = append(queue.waiting, entry)
	position := len(queue.waiting)
	queue.mu.Unlock()

	log.Printf("Matchmaking: player %d joined queue %s (position: %d)", accountID, gameMode, position)

	return "", nil // Match ID will be sent when match is found
}

func (m *Manager) LeaveQueue(accountID uint64) {
	m.mu.RLock()
	for _, queue := range m.queues {
		queue.mu.Lock()
		for i, entry := range queue.waiting {
			if entry.AccountID == accountID {
				queue.waiting = append(queue.waiting[:i], queue.waiting[i+1:]...)
				break
			}
		}
		queue.mu.Unlock()
	}
	m.mu.RUnlock()
}

func (m *Manager) ProcessQueue() {
	m.mu.RLock()
	queues := make([]*Queue, 0, len(m.queues))
	for _, q := range m.queues {
		queues = append(queues, q)
	}
	m.mu.RUnlock()

	for _, queue := range queues {
		queue.mu.Lock()
		if len(queue.waiting) >= queue.minPlayers {
			// Form a match
			entries := queue.waiting[:queue.minPlayers]
			queue.waiting = queue.waiting[queue.minPlayers:]
			queue.mu.Unlock()

			m.formMatch(entries)
		} else {
			queue.mu.Unlock()
		}
	}
}

func (m *Manager) formMatch(entries []*QueueEntry) {
	if len(entries) == 0 {
		return
	}

	matchID := uuid.New().String()
	mapID := entries[0].PreferredMap
	if mapID == "" {
		mapID = "paradise" // default
	}

	log.Printf("Matchmaking: forming match %s with %d players", matchID, len(entries))

	// Create teams
	teams := make([]*protocol.TeamInfo, 0)
	teamSize := (len(entries) + 1) / 2 // Split into 2 teams roughly

	for i, entry := range entries {
		teamIndex := uint32(i / teamSize)
		if teamIndex >= 2 {
			teamIndex = 1
		}

		// Find or create team
		var team *protocol.TeamInfo
		for _, t := range teams {
			if t.TeamIndex == teamIndex {
				team = t
				break
			}
		}
		if team == nil {
			team = &protocol.TeamInfo{
				TeamId:    uint64(uuid.New().ID()),
				TeamName:  "Team " + string(rune('A'+teamIndex)),
				TeamIndex: teamIndex,
			}
			teams = append(teams, team)
		}

		team.MemberIds = append(team.MemberIds, entry.AccountID)

		// Notify player of match found
		if entry.Session != nil && !entry.Session.IsClosed() {
			prepare := &protocol.MatchPrepare{
				MatchId:        matchID,
				SceneName:      getSceneNameForMap(mapID),
				RoundTimeLimit: 300, // 5 minutes
				RoundsToWin:    1,
				Teams:          teams,
			}
			entry.Session.Send(protocol.MessageId_MatchPrepare, prepare)
		}
	}

	// Create lobby for match
	if m.lobbyMgr != nil && m.gateway != nil {
		// Use first player as host
		hostEntry := entries[0]
		lobbyState, err := m.lobbyMgr.JoinLobby(hostEntry.AccountID, hostEntry.Name, "", "", true, "")
		if err == nil && lobbyState != nil {
			// Add all other players to lobby
			for i := 1; i < len(entries); i++ {
				m.lobbyMgr.JoinLobby(entries[i].AccountID, entries[i].Name, lobbyState.LobbyCode, "", false, "")
			}

			// Set lobby to match state
			if internalLobby := m.lobbyMgr.GetLobbyInternal(lobbyState.LobbyId); internalLobby != nil {
				internalLobby.StartMatch()
				internalLobby.SetGameMode(entries[0].GameMode)
				internalLobby.SetMap(mapID)
			}
		}
	}
}

func getSceneNameForMap(mapID string) string {
	switch mapID {
	case "paradise":
		return "PVP_Paradise_Mode_BattleRoyale"
	case "sonoran":
		return "PVP_Sonoran_Mode_BattleRoyale"
	case "workshop":
		return "PVP_Workshop"
	default:
		return "PVP_Paradise_Mode_BattleRoyale"
	}
}