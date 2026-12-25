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
	mu            sync.RWMutex
	queues        map[string]*Queue // gameMode -> queue
	activeMatches map[string]*clashSquadMatch
	lobbyMgr      *lobby.Manager
	gateway       shared.GatewayInterface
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
		queues:        make(map[string]*Queue),
		activeMatches: make(map[string]*clashSquadMatch),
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
	if accountID == 0 {
		return "", fmt.Errorf("account ID is required")
	}
	if sess == nil || sess.IsClosed() {
		return "", fmt.Errorf("session is unavailable")
	}

	minPlayers = minimumPlayersForMode(gameMode, minPlayers)
	if minPlayers > 50 {
		return "", fmt.Errorf("minimum player count %d exceeds queue capacity", minPlayers)
	}
	if partySize < 1 {
		partySize = 1
	}
	normalizedMode := normalizeGameMode(gameMode)
	if normalizedMode == "" {
		return "", fmt.Errorf("game mode is required")
	}
	m.mu.Lock()
	queue, ok := m.queues[normalizedMode]
	if !ok {
		queue = &Queue{
			gameMode:   normalizedMode,
			waiting:    make([]*QueueEntry, 0),
			minPlayers: minPlayers,
			maxPlayers: 50,
		}
		m.queues[normalizedMode] = queue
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
	for _, queued := range queue.waiting {
		if queued != nil && queued.AccountID == accountID {
			queue.mu.Unlock()
			return "", fmt.Errorf("player %d is already queued for %s", accountID, gameMode)
		}
	}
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

		// Disconnected clients must not occupy seats in a newly formed match.
		active := queue.waiting[:0]
		for _, entry := range queue.waiting {
			if entry == nil || entry.Session == nil || entry.Session.IsClosed() {
				continue
			}
			active = append(active, entry)
		}
		for i := len(active); i < len(queue.waiting); i++ {
			queue.waiting[i] = nil
		}
		queue.waiting = active

		if len(queue.waiting) >= queue.minPlayers {
			// Copy the selected entries and clear the consumed backing-array slots.
			// This prevents stale session references being retained by the queue.
			entries := append([]*QueueEntry(nil), queue.waiting[:queue.minPlayers]...)
			oldLength := len(queue.waiting)
			copy(queue.waiting, queue.waiting[queue.minPlayers:])
			newLength := oldLength - queue.minPlayers
			for i := newLength; i < oldLength; i++ {
				queue.waiting[i] = nil
			}
			queue.waiting = queue.waiting[:newLength]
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

	// Register server-authoritative round state before clients receive MatchPrepare.
	// If the 4v4 roster is incomplete, do not send a match that cannot progress.
	if err := m.registerClashSquadMatch(matchID, mapID, teams, entries); err != nil {
		log.Printf("Matchmaking: cannot initialize Clash Squad round state for %s: %v", matchID, err)
		for _, entry := range entries {
			if entry != nil && entry.Session != nil && !entry.Session.IsClosed() {
				entry.Session.Send(protocol.MessageId_MatchmakingResponse, &protocol.MatchmakingResponse{
					Success:      false,
					ErrorMessage: "Could not initialize Clash Squad match",
				})
			}
		}
		return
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
			roundsToWin := int32(1)
		if strings.Contains(normalizeGameMode(entry.GameMode), "clashsquad") {
			roundsToWin = 4 // best-of-seven: first team to four rounds
		}
		prepare := &protocol.MatchPrepare{
			MatchId:        matchID,
			SceneName:      getSceneNameForMode(entry.GameMode, mapID),
			RoundTimeLimit: 300,
			RoundsToWin:    roundsToWin,
			Teams:          teams,
		}
		entry.Session.Send(protocol.MessageId_MatchPrepare, prepare)
	}
}

func normalizeGameMode(gameMode string) string {
	return strings.ToLower(strings.NewReplacer("_", "", "-", "", " ", "").Replace(strings.TrimSpace(gameMode)))
}

func minimumPlayersForMode(gameMode string, requested int) int {
	if strings.Contains(normalizeGameMode(gameMode), "clashsquad") {
		// Free Fire 1.62.2 release target: Clash Squad is fixed at 4v4.
		// A client-supplied minimum must never turn this into an uneven match.
		return 8
	}
	if requested <= 0 {
		return 2
	}
	return requested
}

// QueuePosition returns a 1-based position for a queued account, or zero if
// the account has already been matched, disconnected, or left the queue.
func (m *Manager) QueuePosition(gameMode string, accountID uint64) int {
	m.mu.RLock()
	queue := m.queues[normalizeGameMode(gameMode)]
	m.mu.RUnlock()
	if queue == nil {
		return 0
	}

	queue.mu.Lock()
	defer queue.mu.Unlock()
	for i, entry := range queue.waiting {
		if entry != nil && entry.AccountID == accountID {
			return i + 1
		}
	}
	return 0
}
func getSceneNameForMode(gameMode, mapID string) string {
	mapKey := normalizeGameMode(mapID)
	if strings.Contains(normalizeGameMode(gameMode), "clashsquad") {
		switch mapKey {
		case "paradise", "bermuda", "":
			return "PVP_Paradise_Mode_CS"
		case "sonoran", "kalahari":
			return "PVP_Sonoran_Mode_CS"
		case "workshop":
			return "PVP_Workshop_Mode_CS"
		case "azores":
			return "PVP_Azores_Mode_CS"
		case "neoparadise":
			return "PVP_NeoParadise_Mode_CS"
		default:
			// Do not silently send a Battle Royale scene to a Clash Squad client.
			return "PVP_Paradise_Mode_CS"
		}
	}

	switch mapKey {
	case "paradise", "bermuda", "":
		return "PVP_Paradise_Mode_BattleRoyale"
	case "sonoran", "kalahari":
		return "PVP_Sonoran_Mode_BattleRoyale"
	case "workshop":
		return "PVP_Workshop"
	default:
		return "PVP_Paradise_Mode_BattleRoyale"
	}
}