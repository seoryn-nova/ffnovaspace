package matchmaking

import (
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"

	"ffnova/backend/protocol"
)

const (
	// These phase values belong to the current FFNOVA-internal protocol.
	// They are not claimed to match the original Free Fire client enum.
	ClashSquadPhaseReady     int32 = 0
	ClashSquadPhaseActive    int32 = 1
	ClashSquadPhaseRoundOver int32 = 2
	ClashSquadPhaseComplete  int32 = 3

	ClashSquadRoundsToWin  int32 = 4
	ClashSquadRoundSeconds       = 300
)

type clashSquadSession interface {
	Send(msgID protocol.MessageId, pb interface{})
	IsClosed() bool
}

type clashSquadPlayer struct {
	accountID uint64
	teamID    uint64
	name      string
	session   clashSquadSession
	alive     bool

	totalKills   int32
	totalDeaths  int32
	totalDamage  int32
	roundKills   int32
	roundDeaths  int32
	roundDamage  int32
}

type clashSquadTeam struct {
	id        uint64
	name      string
	index     uint32
	memberIDs []uint64
	roundsWon int32
}

type clashSquadMatch struct {
	mu sync.Mutex

	id             string
	mapID          string
	phase          int32
	currentRound   int32
	roundsToWin    int32
	roundTimeLimit time.Duration
	roundStartedAt time.Time
	teams          []*clashSquadTeam
	players        map[uint64]*clashSquadPlayer
}

func (m *Manager) registerClashSquadMatch(matchID, mapID string, teams []*protocol.TeamInfo, entries []*QueueEntry) error {
	if len(entries) == 0 || entries[0] == nil {
		return fmt.Errorf("match has no valid queue entries")
	}
	if !strings.Contains(normalizeGameMode(entries[0].GameMode), "clashsquad") {
		return nil
	}
	if len(entries) != 8 || len(teams) != 2 {
		return fmt.Errorf("Clash Squad requires exactly eight players in two teams; got %d players and %d teams", len(entries), len(teams))
	}

	runtime := &clashSquadMatch{
		id:             matchID,
		mapID:          mapID,
		phase:          ClashSquadPhaseReady,
		roundsToWin:    ClashSquadRoundsToWin,
		roundTimeLimit: ClashSquadRoundSeconds * time.Second,
		players:        make(map[uint64]*clashSquadPlayer, 8),
		teams:          make([]*clashSquadTeam, 0, 2),
	}

	teamByAccount := make(map[uint64]*clashSquadTeam, 8)
	for _, source := range teams {
		if source == nil || source.TeamId == 0 || len(source.MemberIds) != 4 {
			return fmt.Errorf("invalid Clash Squad team roster")
		}
		team := &clashSquadTeam{
			id:        source.TeamId,
			name:      source.TeamName,
			index:     source.TeamIndex,
			memberIDs: append([]uint64(nil), source.MemberIds...),
		}
		runtime.teams = append(runtime.teams, team)
		for _, accountID := range team.memberIDs {
			if _, exists := teamByAccount[accountID]; exists {
				return fmt.Errorf("account %d appears in more than one team", accountID)
			}
			teamByAccount[accountID] = team
		}
	}

	for _, entry := range entries {
		if entry == nil || entry.AccountID == 0 || entry.Session == nil || entry.Session.IsClosed() {
			return fmt.Errorf("invalid or disconnected player in Clash Squad roster")
		}
		team := teamByAccount[entry.AccountID]
		if team == nil {
			return fmt.Errorf("account %d is missing from team roster", entry.AccountID)
		}
		playerSession, ok := entry.Session.(clashSquadSession)
		if !ok {
			return fmt.Errorf("session for account %d cannot receive match updates", entry.AccountID)
		}
		runtime.players[entry.AccountID] = &clashSquadPlayer{
			accountID: entry.AccountID,
			teamID:    team.id,
			name:      entry.Name,
			session:   playerSession,
			alive:     true,
		}
	}
	if len(teamByAccount) != 8 || len(runtime.players) != 8 {
		return fmt.Errorf("Clash Squad roster is incomplete")
	}

	m.mu.Lock()
	if m.activeMatches == nil {
		m.activeMatches = make(map[string]*clashSquadMatch)
	}
	m.activeMatches[matchID] = runtime
	m.mu.Unlock()
	return nil
}

func (m *Manager) getClashSquadMatch(matchID string) (*clashSquadMatch, error) {
	m.mu.RLock()
	match := m.activeMatches[matchID]
	m.mu.RUnlock()
	if match == nil {
		return nil, fmt.Errorf("Clash Squad match %q not found", matchID)
	}
	return match, nil
}

// StartClashSquadRound starts the next round after MatchPrepare or a completed
// non-final round. The caller must invoke it only when the client-side arena
// is ready; no client message currently triggers this automatically.
func (m *Manager) StartClashSquadRound(matchID string) error {
	match, err := m.getClashSquadMatch(matchID)
	if err != nil {
		return err
	}

	match.mu.Lock()
	if match.phase == ClashSquadPhaseComplete {
		match.mu.Unlock()
		return fmt.Errorf("match is already complete")
	}
	if match.phase != ClashSquadPhaseReady && match.phase != ClashSquadPhaseRoundOver {
		match.mu.Unlock()
		return fmt.Errorf("cannot start a round while phase is %d", match.phase)
	}
	match.currentRound++
	match.phase = ClashSquadPhaseActive
	match.roundStartedAt = time.Now()
	for _, player := range match.players {
		player.alive = true
		player.roundKills = 0
		player.roundDeaths = 0
		player.roundDamage = 0
	}
	state := match.stateUpdateLocked()
	sessions := match.activeSessionsLocked()
	match.mu.Unlock()

	broadcastClashSquad(sessions, protocol.MessageId_MatchStateUpdate, state)
	return nil
}

// RecordClashSquadElimination records a server-validated elimination. It must
// not be called directly from an untrusted client Kill event. It returns true
// when this elimination ends the current round.
func (m *Manager) RecordClashSquadElimination(matchID string, attackerID, victimID uint64, damage int32) (bool, error) {
	match, err := m.getClashSquadMatch(matchID)
	if err != nil {
		return false, err
	}

	match.mu.Lock()
	if match.phase != ClashSquadPhaseActive {
		match.mu.Unlock()
		return false, fmt.Errorf("round is not active")
	}
	attacker := match.players[attackerID]
	victim := match.players[victimID]
	if attacker == nil || victim == nil {
		match.mu.Unlock()
		return false, fmt.Errorf("attacker or victim is not in this match")
	}
	if attackerID == victimID || attacker.teamID == victim.teamID {
		match.mu.Unlock()
		return false, fmt.Errorf("elimination must be against an opposing player")
	}
	if !attacker.alive {
		match.mu.Unlock()
		return false, fmt.Errorf("eliminated player cannot record a kill")
	}
	if !victim.alive {
		match.mu.Unlock()
		return false, fmt.Errorf("victim is already eliminated")
	}
	if damage < 0 {
		match.mu.Unlock()
		return false, fmt.Errorf("damage cannot be negative")
	}

	victim.alive = false
	victim.totalDeaths++
	victim.roundDeaths++
	attacker.totalKills++
	attacker.roundKills++
	attacker.totalDamage += damage
	attacker.roundDamage += damage

	aliveByTeam := map[uint64]int{}
	for _, player := range match.players {
		if player.alive {
			aliveByTeam[player.teamID]++
		}
	}

	var winningTeamID uint64
	roundEnded := false
	for _, team := range match.teams {
		if aliveByTeam[team.id] == 0 {
			for _, candidate := range match.teams {
				if candidate.id != team.id && aliveByTeam[candidate.id] > 0 {
					winningTeamID = candidate.id
					break
				}
			}
			roundEnded = true
			break
		}
	}

	if !roundEnded {
		state := match.stateUpdateLocked()
		sessions := match.activeSessionsLocked()
		match.mu.Unlock()
		broadcastClashSquad(sessions, protocol.MessageId_MatchStateUpdate, state)
		return false, nil
	}

	for _, team := range match.teams {
		if team.id == winningTeamID {
			team.roundsWon++
			break
		}
	}
	roundResult := match.roundResultLocked(winningTeamID)
	match.phase = ClashSquadPhaseRoundOver
	matchOver := false
	if winningTeamID != 0 {
		for _, team := range match.teams {
			if team.id == winningTeamID && team.roundsWon >= match.roundsToWin {
				match.phase = ClashSquadPhaseComplete
				matchOver = true
				break
			}
		}
	}
	state := match.stateUpdateLocked()
	sessions := match.activeSessionsLocked()
	var matchResult *protocol.MatchResult
	if matchOver {
		matchResult = match.matchResultLocked(winningTeamID)
	}
	match.mu.Unlock()

	broadcastClashSquad(sessions, protocol.MessageId_RoundResult, roundResult)
	broadcastClashSquad(sessions, protocol.MessageId_MatchStateUpdate, state)
	if matchResult != nil {
		broadcastClashSquad(sessions, protocol.MessageId_MatchResult, matchResult)
	}
	return true, nil
}

func (m *clashSquadMatch) activeSessionsLocked() []clashSquadSession {
	sessions := make([]clashSquadSession, 0, len(m.players))
	for _, player := range m.players {
		if player.session != nil && !player.session.IsClosed() {
			sessions = append(sessions, player.session)
		}
	}
	return sessions
}

func (m *clashSquadMatch) stateUpdateLocked() *protocol.MatchStateUpdate {
	teams := make([]*protocol.TeamState, 0, len(m.teams))
	for _, team := range m.teams {
		teams = append(teams, &protocol.TeamState{
			TeamId:    team.id,
			TeamName:  team.name,
			MemberIds: append([]uint64(nil), team.memberIDs...),
			TeamIndex: team.index,
			Score:     team.roundsWon,
			RoundsWon: team.roundsWon,
		})
	}
	var remaining float32
	if m.phase == ClashSquadPhaseActive {
		remaining = float32(m.roundTimeLimit.Seconds() - time.Since(m.roundStartedAt).Seconds())
		if remaining < 0 {
			remaining = 0
		}
	}
	return &protocol.MatchStateUpdate{
		MatchId:            m.id,
		Phase:              m.phase,
		RoundTimeRemaining: remaining,
		CurrentRound:       m.currentRound,
		Teams:              teams,
		CustomData: map[string]string{
			"mode": "clash_squad",
			"map":  m.mapID,
		},
	}
}

func (m *clashSquadMatch) roundResultLocked(winningTeamID uint64) *protocol.RoundResult {
	accounts := make([]uint64, 0, len(m.players))
	for accountID := range m.players {
		accounts = append(accounts, accountID)
	}
	sort.Slice(accounts, func(i, j int) bool { return accounts[i] < accounts[j] })

	stats := make([]*protocol.PlayerRoundStats, 0, len(accounts))
	for _, accountID := range accounts {
		player := m.players[accountID]
		stats = append(stats, &protocol.PlayerRoundStats{
			AccountId:  accountID,
			Kills:      player.roundKills,
			Deaths:     player.roundDeaths,
			DamageDealt: player.roundDamage,
		})
	}
	return &protocol.RoundResult{
		RoundNumber:   m.currentRound,
		WinningTeamId: winningTeamID,
		PlayerStats:   stats,
	}
}

func (m *clashSquadMatch) matchResultLocked(winningTeamID uint64) *protocol.MatchResult {
	accounts := make([]uint64, 0, len(m.players))
	for accountID := range m.players {
		accounts = append(accounts, accountID)
	}
	sort.Slice(accounts, func(i, j int) bool { return accounts[i] < accounts[j] })

	playerStats := make([]*protocol.PlayerMatchStats, 0, len(accounts))
	for _, accountID := range accounts {
		player := m.players[accountID]
		playerStats = append(playerStats, &protocol.PlayerMatchStats{
			AccountId: accountID,
			Kills:     player.totalKills,
			Deaths:    player.totalDeaths,
			Score:     player.totalKills*100 + player.totalDamage,
		})
	}

	teams := make([]*protocol.TeamState, 0, len(m.teams))
	for _, team := range m.teams {
		teams = append(teams, &protocol.TeamState{
			TeamId:    team.id,
			TeamName:  team.name,
			MemberIds: append([]uint64(nil), team.memberIDs...),
			TeamIndex: team.index,
			Score:     team.roundsWon,
			RoundsWon: team.roundsWon,
		})
	}
	return &protocol.MatchResult{
		MatchId:       m.id,
		WinningTeamId: winningTeamID,
		FinalTeams:    teams,
		PlayerStats:   playerStats,
	}
}

func broadcastClashSquad(sessions []clashSquadSession, messageID protocol.MessageId, payload interface{}) {
	for _, sess := range sessions {
		if sess != nil && !sess.IsClosed() {
			sess.Send(messageID, payload)
		}
	}
}
