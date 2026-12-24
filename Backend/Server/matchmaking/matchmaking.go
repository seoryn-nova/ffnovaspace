package matchmaking

import (
	"fmt"
	"log"
	"strings"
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
		SetMatchID(matchID string)
		SetLobbyID(lobbyID string)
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
	SetMatchID(matchID string)
	SetLobbyID(lobbyID string)
}) (string, error) {
	minPlayers = minimumPlayersForMode(gameMode, minPlayers)
	if minPlayers > 50 {
		return "", fmt.Errorf("minimum player count %d exceeds queue capacity", minPlayers)
	}
	if partySize < 1 {
		partySize = 1
	}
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
		mapID = "paradise"
	}

	log.Printf("Matchmaking: forming match %s with %d players", matchID, len(entries))

	// Build both teams completely before notifying any client. The previous
	// loop sent a partial Teams slice to early entries, so players received
	// different rosters depending on their queue position.
	teams := make([]*protocol.TeamInfo, 0, 2)
	teamSize := (len(entries) + 1) / 2
	for i, entry := range entries {
		teamIndex := uint32(i / teamSize)
		if teamIndex >= 2 {
			teamIndex = 1
		}
		var team *protocol.TeamInfo
		for _, candidate := range teams {
			if candidate.TeamIndex == teamIndex {
				team = candidate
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
	}

	// Bind every accepted session to the match before delivering MatchPrepare.
	for _, entry := range entries {
		if entry.Session == nil {
			continue
		}
		entry.Session.SetMatchID(matchID)
	}

	// Create the lobby and store the same lobby ID in every participating
	// session, so subsequent lobby/gameplay messages can be routed.
	if m.lobbyMgr != nil {
		hostEntry := entries[0]
		lobbyState, err := m.lobbyMgr.JoinLobby(hostEntry.AccountID, hostEntry.Name, "", "", true, "")
		if err != nil {
			log.Printf("Matchmaking: failed to create lobby for match %s: %v", matchID, err)
		} else if lobbyState != nil {
			if hostEntry.Session != nil {
				hostEntry.Session.SetLobbyID(lobbyState.LobbyId)
			}
			for i := 1; i < len(entries); i++ {
				entry := entries[i]
				if _, joinErr := m.lobbyMgr.JoinLobby(entry.AccountID, entry.Name, lobbyState.LobbyCode, "", false, ""); joinErr != nil {
					log.Printf("Matchmaking: player %d failed to join lobby %s: %v", entry.AccountID, lobbyState.LobbyId, joinErr)
					continue
				}
				if entry.Session != nil {
					entry.Session.SetLobbyID(lobbyState.LobbyId)
				}
			}
			if internalLobby := m.lobbyMgr.GetLobbyInternal(lobbyState.LobbyId); internalLobby != nil {
				internalLobby.StartMatch()
				internalLobby.SetGameMode(entries[0].GameMode)
				internalLobby.SetMap(mapID)
			}
		}
	}

	// Now every player receives the same complete team roster.
	for _, entry := range entries {
		if entry.Session == nil || entry.Session.IsClosed() {
			continue
		}
		prepare := &protocol.MatchPrepare{
			MatchId:        matchID,
			SceneName:      getSceneNameForMap(mapID),
			RoundTimeLimit: 300,
			RoundsToWin:    1,
			Teams:          teams,
		}
		entry.Session.Send(protocol.MessageId_MatchPrepare, prepare)
	}
}

func minimumPlayersForMode(gameMode string, requested int) int {
	normalized := strings.ToLower(strings.NewReplacer("_", "", "-", "", " ", "").Replace(gameMode))
	if strings.Contains(normalized, "clashsquad") {
		// Clash Squad is 4v4. Never start a smaller match because a client
		// omitted or sent a too-small minimum-player hint.
		if requested < 8 {
			return 8
		}
		return requested
	}
	if requested <= 0 {
		return 2
	}
	return requested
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