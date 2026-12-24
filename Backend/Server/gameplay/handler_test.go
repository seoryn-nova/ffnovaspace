package gameplay

import (
	"strconv"
	"testing"

	"ffnova/backend/protocol"
	"ffnova/backend/server/session"
	"google.golang.org/protobuf/proto"
)

// MockMatchManager implements MatchManagerInterface for testing
type MockMatchManager struct {
	matches     map[string]*MatchState
	players     map[string]*PlayerState
	lastAction  *protocol.PlayerAction
	lastEvent   *protocol.CombatEvent
	lastPos     *protocol.PositionUpdate
	lastRespawn *protocol.RespawnRequest
}

func NewMockMatchManager() *MockMatchManager {
	return &MockMatchManager{
		matches: make(map[string]*MatchState),
		players: make(map[string]*PlayerState),
	}
}

func (m *MockMatchManager) GetMatch(matchID string) *MatchState {
	return m.matches[matchID]
}

func (m *MockMatchManager) GetPlayerState(matchID string, accountID uint64) *PlayerState {
	key := matchID + ":" + strconv.FormatUint(accountID, 10)
	return m.players[key]
}

func (m *MockMatchManager) UpdatePlayerPosition(matchID string, accountID uint64, pos protocol.Vector3, rot protocol.Quaternion, vel protocol.Vector3, state int32, stance int32) {
	key := matchID + ":" + strconv.FormatUint(accountID, 10)
	if m.players[key] == nil {
		m.players[key] = &PlayerState{AccountID: accountID}
	}
	m.players[key].Position = pos
	m.players[key].Rotation = rot
}

func (m *MockMatchManager) ProcessCombatEvent(matchID string, event *protocol.CombatEvent) (bool, string, float64) {
	m.lastEvent = event
	return true, "", float64(event.Damage)
}

func (m *MockMatchManager) ProcessPlayerAction(matchID string, accountID uint64, action *protocol.PlayerAction) {
	m.lastAction = action
}

func (m *MockMatchManager) RespawnPlayer(matchID string, accountID uint64, pos protocol.Vector3, rot protocol.Quaternion) {
	m.lastRespawn = &protocol.RespawnRequest{AccountId: accountID, Position: &pos, Rotation: &rot}
}

func (m *MockMatchManager) BroadcastToMatch(matchID string, msgID protocol.MessageId, pb proto.Message) {
	// No-op for testing
}

func (m *MockMatchManager) SendToPlayer(accountID uint64, msgID protocol.MessageId, pb proto.Message) {
	// No-op for testing
}

func TestGameplayHandler_HandlePlayerAction(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: true}

	handler := NewGameplayHandler(mockMM)

	action := &protocol.PlayerAction{
		Type: protocol.PlayerAction_Move,
		Position: &protocol.Vector3{X: 10, Y: 0, Z: 20},
		Rotation: &protocol.Quaternion{W: 1},
		Timestamp: 1234567890.0,
	}
	data, _ := proto.Marshal(action)

	// Call internal handler method directly
	handler.handlePlayerAction(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	if mockMM.lastAction == nil {
		t.Error("Expected PlayerAction to be processed")
	}
	if mockMM.lastAction.Type != protocol.PlayerAction_Move {
		t.Errorf("Action type mismatch: got %v, want Move", mockMM.lastAction.Type)
	}
}

func TestGameplayHandler_HandleCombatEvent(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: true}

	handler := NewGameplayHandler(mockMM)

	event := &protocol.CombatEvent{
		Type:       protocol.CombatEvent_HitConfirmed,
		AttackerId: 123,
		TargetId:   456,
		WeaponId:   3001,
		HitPosition: &protocol.Vector3{X: 10, Y: 2, Z: 5},
		Damage:     35.0,
		IsHeadshot: false,
		Timestamp:  1234567890.0,
	}
	data, _ := proto.Marshal(event)

	handler.handleCombatEvent(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	if mockMM.lastEvent == nil {
		t.Error("Expected CombatEvent to be processed")
	}
	if mockMM.lastEvent.Damage != 35.0 {
		t.Errorf("Damage mismatch: got %f, want 35.0", mockMM.lastEvent.Damage)
	}
}

func TestGameplayHandler_HandlePositionUpdate(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: true}

	handler := NewGameplayHandler(mockMM)

	update := &protocol.PositionUpdate{
		AccountId:    123,
		Position:     &protocol.Vector3{X: 100, Y: 50, Z: -200},
		Rotation:     &protocol.Quaternion{W: 1},
		Velocity:     &protocol.Vector3{X: 5, Y: 0, Z: 0},
		MovementState: 1,
		Stance:       0,
		Timestamp:    1234567890.0,
	}
	data, _ := proto.Marshal(update)

	handler.handlePositionUpdate(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	player := mockMM.GetPlayerState("match-1", 123)
	if player == nil {
		t.Error("Player state not updated")
	}
	if player.Position.X != 100 || player.Position.Z != -200 {
		t.Errorf("Position not updated correctly: %+v", player.Position)
	}
}

func TestGameplayHandler_HandleRespawnRequest(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: false}

	handler := NewGameplayHandler(mockMM)

	req := &protocol.RespawnRequest{
		AccountId: 123,
		Position:  &protocol.Vector3{X: 0, Y: 10, Z: 0},
		Rotation:  &protocol.Quaternion{W: 1},
	}
	data, _ := proto.Marshal(req)

	handler.handleRespawnRequest(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	if mockMM.lastRespawn == nil {
		t.Error("Expected RespawnRequest to be processed")
	}
	if mockMM.lastRespawn.AccountId != 123 {
		t.Errorf("Respawn AccountId mismatch")
	}
}

func TestGameplayHandler_HandleEnterVehicle(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: true}

	handler := NewGameplayHandler(mockMM)

	req := &protocol.EnterVehicleRequest{
		AccountId:   123,
		VehicleId:   "veh-1",
		SeatIndex:   0,
	}
	data, _ := proto.Marshal(req)

	handler.handleEnterVehicle(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	if mockMM.lastAction == nil {
		t.Error("Expected PlayerAction to be processed for EnterVehicle")
	}
	if mockMM.lastAction.Type != protocol.PlayerAction_EnterVehicle {
		t.Errorf("Action type mismatch: got %v, want EnterVehicle", mockMM.lastAction.Type)
	}
}

func TestGameplayHandler_HandleExitVehicle(t *testing.T) {
	mockMM := NewMockMatchManager()
	mockMM.matches["match-1"] = &MatchState{MatchID: "match-1"}
	mockMM.players["match-1:123"] = &PlayerState{AccountID: 123, MatchID: "match-1", IsAlive: true}

	handler := NewGameplayHandler(mockMM)

	req := &protocol.ExitVehicleRequest{
		AccountId: 123,
		VehicleId: "veh-1",
	}
	data, _ := proto.Marshal(req)

	handler.handleExitVehicle(&session.PlayerState{AccountID: 123, MatchID: "match-1"}, data)

	if mockMM.lastAction == nil {
		t.Error("Expected PlayerAction to be processed for ExitVehicle")
	}
	if mockMM.lastAction.Type != protocol.PlayerAction_ExitVehicle {
		t.Errorf("Action type mismatch: got %v, want ExitVehicle", mockMM.lastAction.Type)
	}
}