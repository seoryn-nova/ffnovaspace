package matchmaking

import (
	"testing"

	"ffnova/backend/protocol"
)

type fakeQueueSession struct {
	matchID string
	lobbyID string
	closed  bool
	sent    []interface{}
}

func (s *fakeQueueSession) Send(_ protocol.MessageId, message interface{}) {
	s.sent = append(s.sent, message)
}

func (s *fakeQueueSession) IsClosed() bool { return s.closed }
func (s *fakeQueueSession) SetMatchID(id string) { s.matchID = id }
func (s *fakeQueueSession) SetLobbyID(id string) { s.lobbyID = id }

func TestMinimumPlayersForMode(t *testing.T) {
	tests := []struct {
		name string
		mode string
		requested int
		want int
	}{
		{name: "Clash Squad default is 4v4", mode: "clash_squad", requested: 0, want: 8},
		{name: "Clash Squad cannot be undersized", mode: "ClashSquad", requested: 4, want: 8},
		{name: "Clash Squad ignores oversized client minimum", mode: "clash_squad_ranked", requested: 12, want: 8},
		{name: "Other mode default", mode: "battle_royale", requested: 0, want: 2},
		{name: "Other mode respects requested minimum", mode: "lone_wolf", requested: 2, want: 2},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if got := minimumPlayersForMode(tt.mode, tt.requested); got != tt.want {
				t.Fatalf("minimumPlayersForMode(%q, %d) = %d, want %d", tt.mode, tt.requested, got, tt.want)
			}
		})
	}
}

func TestFormMatchSendsCompleteTeamsAndBindsSessions(t *testing.T) {
	manager := NewManager()
	entries := make([]*QueueEntry, 8)
	sessions := make([]*fakeQueueSession, 8)
	for i := range entries {
		sessions[i] = &fakeQueueSession{}
		entries[i] = &QueueEntry{
			AccountID: uint64(1000 + i),
			Name: "player",
			GameMode: "clash_squad",
			PreferredMap: "paradise",
			Session: sessions[i],
		}
	}

	manager.formMatch(entries)

	allMembers := 0
	for i, sess := range sessions {
		if sess.matchID == "" {
			t.Fatalf("player %d was not bound to the formed match", i)
		}
		if len(sess.sent) != 1 {
			t.Fatalf("player %d received %d messages, want one MatchPrepare", i, len(sess.sent))
		}
		prepare, ok := sess.sent[0].(*protocol.MatchPrepare)
		if !ok {
			t.Fatalf("player %d received %T, want *protocol.MatchPrepare", i, sess.sent[0])
		}
		if prepare.MatchId != sess.matchID {
			t.Fatalf("player %d MatchPrepare id %q differs from session match id %q", i, prepare.MatchId, sess.matchID)
		}
		if len(prepare.Teams) != 2 {
			t.Fatalf("player %d received %d teams, want two complete teams", i, len(prepare.Teams))
		}
		memberCount := 0
		for _, team := range prepare.Teams {
			memberCount += len(team.MemberIds)
		}
		if memberCount != 8 {
			t.Fatalf("player %d received roster with %d members, want all 8", i, memberCount)
		}
		if i == 0 {
			allMembers = memberCount
		} else if memberCount != allMembers {
			t.Fatalf("player %d received a different roster size", i)
		}
	}
}

func TestJoinQueueRejectsDuplicateAccount(t *testing.T) {
	manager := NewManager()
	sess := &fakeQueueSession{}
	if _, err := manager.JoinQueue(42, "player", "clash_squad", "paradise", 1, 0, sess); err != nil {
		t.Fatalf("first queue join failed: %v", err)
	}
	if _, err := manager.JoinQueue(42, "player", "ClashSquad", "paradise", 1, 0, sess); err == nil {
		t.Fatal("duplicate account was accepted into the same normalized queue")
	}
	if got := manager.QueuePosition("clash-squad", 42); got != 1 {
		t.Fatalf("queue position = %d, want 1", got)
	}
}

func TestProcessQueueDropsClosedSessionsBeforeFormingMatch(t *testing.T) {
	manager := NewManager()
	sessions := make([]*fakeQueueSession, 9)
	for i := range sessions {
		sessions[i] = &fakeQueueSession{}
		_, err := manager.JoinQueue(uint64(100+i), "player", "clash_squad", "paradise", 1, 0, sessions[i])
		if err != nil {
			t.Fatalf("queue join %d failed: %v", i, err)
		}
	}
	// Simulate a disconnect after queue insertion but before the next tick.
	sessions[0].closed = true

	manager.ProcessQueue()

	if sessions[0].matchID != "" {
		t.Fatal("closed session was assigned to a match")
	}
	for i := 1; i < len(sessions); i++ {
		if sessions[i].matchID == "" {
			t.Fatalf("active session %d was not assigned to the completed 4v4 queue", i)
		}
		if len(sessions[i].sent) != 1 {
			t.Fatalf("active session %d received %d messages, want one MatchPrepare", i, len(sessions[i].sent))
		}
	}
}

func TestGetSceneNameForModeUsesClashSquadScenes(t *testing.T) {
	tests := []struct {
		mode string
		mapID string
		want string
	}{
		{mode: "clash_squad", mapID: "paradise", want: "PVP_Paradise_Mode_CS"},
		{mode: "ClashSquad", mapID: "sonoran", want: "PVP_Sonoran_Mode_CS"},
		{mode: "clash-squad", mapID: "workshop", want: "PVP_Workshop_Mode_CS"},
		{mode: "clash_squad", mapID: "azores", want: "PVP_Azores_Mode_CS"},
		{mode: "clash_squad", mapID: "neoparadise", want: "PVP_NeoParadise_Mode_CS"},
		{mode: "battle_royale", mapID: "paradise", want: "PVP_Paradise_Mode_BattleRoyale"},
	}

	for _, tt := range tests {
		t.Run(tt.mode+"/"+tt.mapID, func(t *testing.T) {
			if got := getSceneNameForMode(tt.mode, tt.mapID); got != tt.want {
				t.Fatalf("getSceneNameForMode(%q, %q) = %q, want %q", tt.mode, tt.mapID, got, tt.want)
			}
		})
	}
}


func TestClashSquadRoundLifecycleEndsAtFourRounds(t *testing.T) {
	manager := NewManager()
	entries := make([]*QueueEntry, 8)
	sessions := make([]*fakeQueueSession, 8)
	for i := range entries {
		sessions[i] = &fakeQueueSession{}
		entries[i] = &QueueEntry{
			AccountID:    uint64(2000 + i),
			Name:         "round-player",
			GameMode:     "clash_squad",
			PreferredMap: "paradise",
			Session:      sessions[i],
		}
	}

	manager.formMatch(entries)
	matchID := sessions[0].matchID
	if matchID == "" {
		t.Fatal("formMatch did not assign a match ID")
	}
	if _, err := manager.getClashSquadMatch(matchID); err != nil {
		t.Fatalf("Clash Squad round state was not registered: %v", err)
	}

	var winningTeamID uint64
	for round := int32(1); round <= ClashSquadRoundsToWin; round++ {
		if err := manager.StartClashSquadRound(matchID); err != nil {
			t.Fatalf("start round %d: %v", round, err)
		}

		for victimIndex := 4; victimIndex < 8; victimIndex++ {
			roundEnded, err := manager.RecordClashSquadElimination(
				matchID,
				2000,
				uint64(2000+victimIndex),
				38,
			)
			if err != nil {
				t.Fatalf("round %d elimination of player %d: %v", round, victimIndex, err)
			}
			wantEnded := victimIndex == 7
			if roundEnded != wantEnded {
				t.Fatalf("round %d elimination of player %d ended=%t, want %t", round, victimIndex, roundEnded, wantEnded)
			}
		}
	}

	if err := manager.StartClashSquadRound(matchID); err == nil {
		t.Fatal("completed match accepted another round")
	}

	for i, sess := range sessions {
		var roundResults []*protocol.RoundResult
		var matchResults []*protocol.MatchResult
		for _, sent := range sess.sent {
			switch message := sent.(type) {
			case *protocol.RoundResult:
				roundResults = append(roundResults, message)
			case *protocol.MatchResult:
				matchResults = append(matchResults, message)
			}
		}
		if len(roundResults) != int(ClashSquadRoundsToWin) {
			t.Fatalf("player %d received %d RoundResult messages, want %d", i, len(roundResults), ClashSquadRoundsToWin)
		}
		if len(matchResults) != 1 {
			t.Fatalf("player %d received %d MatchResult messages, want one", i, len(matchResults))
		}
		if matchResults[0].MatchId != matchID {
			t.Fatalf("player %d received result for match %q, want %q", i, matchResults[0].MatchId, matchID)
		}
		if len(matchResults[0].FinalTeams) != 2 {
			t.Fatalf("player %d final result has %d teams, want two", i, len(matchResults[0].FinalTeams))
		}
		if len(matchResults[0].PlayerStats) != 8 {
			t.Fatalf("player %d final result has %d player stats, want eight", i, len(matchResults[0].PlayerStats))
		}
		if i == 0 {
			winningTeamID = matchResults[0].WinningTeamId
		} else if matchResults[0].WinningTeamId != winningTeamID {
			t.Fatalf("player %d received winning team %d, want %d", i, matchResults[0].WinningTeamId, winningTeamID)
		}
		if len(roundResults[0].PlayerStats) != 8 {
			t.Fatalf("player %d round result contains %d player stats, want eight", i, len(roundResults[0].PlayerStats))
		}
	}
	if winningTeamID == 0 {
		t.Fatal("final result has no winning team")
	}
}

func TestClashSquadRejectsFriendlyAndRepeatedEliminations(t *testing.T) {
	manager := NewManager()
	entries := make([]*QueueEntry, 8)
	for i := range entries {
		entries[i] = &QueueEntry{
			AccountID: uint64(3000 + i),
			Name:      "validation-player",
			GameMode:  "clash_squad",
			Session:   &fakeQueueSession{},
		}
	}
	manager.formMatch(entries)
	matchID := entries[0].Session.(*fakeQueueSession).matchID
	if err := manager.StartClashSquadRound(matchID); err != nil {
		t.Fatalf("start round: %v", err)
	}
	if _, err := manager.RecordClashSquadElimination(matchID, 3000, 3001, 20); err == nil {
		t.Fatal("friendly elimination was accepted")
	}
	if _, err := manager.RecordClashSquadElimination(matchID, 3000, 3004, 20); err != nil {
		t.Fatalf("first opposing elimination failed: %v", err)
	}
	if _, err := manager.RecordClashSquadElimination(matchID, 3000, 3004, 20); err == nil {
		t.Fatal("duplicate elimination of an already-dead player was accepted")
	}
}
