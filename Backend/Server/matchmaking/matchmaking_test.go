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
