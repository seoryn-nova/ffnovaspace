package protocol

import (
	"testing"
)

// TestMessageIdUniqueness verifies that all MessageId constants have unique values
func TestMessageIdUniqueness(t *testing.T) {
	ids := map[MessageId]string{
		MessageId_ClientHello:          "ClientHello",
		MessageId_ServerHello:          "ServerHello",
		MessageId_TestSessionRequest:   "TestSessionRequest",
		MessageId_TestSessionResponse:  "TestSessionResponse",
		MessageId_JoinLobbyRequest:     "JoinLobbyRequest",
		MessageId_JoinLobbyResponse:    "JoinLobbyResponse",
		MessageId_LeaveLobbyRequest:    "LeaveLobbyRequest",
		MessageId_LobbyStateUpdate:     "LobbyStateUpdate",
		MessageId_MatchmakingRequest:   "MatchmakingRequest",
		MessageId_MatchmakingResponse:  "MatchmakingResponse",
		MessageId_MatchPrepare:         "MatchPrepare",
		MessageId_Heartbeat:            "Heartbeat",
		MessageId_HeartbeatAck:         "HeartbeatAck",
		MessageId_ErrorResponse:        "ErrorResponse",
		MessageId_DisconnectNotice:     "DisconnectNotice",
		MessageId_PlayerAction:         "PlayerAction",
		MessageId_CombatEvent:          "CombatEvent",
		MessageId_PositionUpdate:       "PositionUpdate",
		MessageId_MatchStateUpdate:     "MatchStateUpdate",
		MessageId_RoundResult:          "RoundResult",
		MessageId_MatchResult:          "MatchResult",
		MessageId_RespawnRequest:       "RespawnRequest",
		MessageId_ZoneUpdate:           "ZoneUpdate",
		MessageId_AirdropInfo:          "AirdropInfo",
		MessageId_ObjectiveUpdate:      "ObjectiveUpdate",
		MessageId_WeaponUpgrade:        "WeaponUpgrade",
		MessageId_VehicleStateUpdate:   "VehicleStateUpdate",
		MessageId_EnterVehicleRequest:  "EnterVehicleRequest",
		MessageId_ExitVehicleRequest:   "ExitVehicleRequest",
		MessageId_BotCommand:           "BotCommand",
		MessageId_BotStateUpdate:       "BotStateUpdate",
		MessageId_Envelope:             "Envelope",
	}

	seen := make(map[MessageId]string)
	for id, name := range ids {
		if existing, ok := seen[id]; ok {
			t.Errorf("Duplicate MessageId %d: %s and %s", id, existing, name)
		}
		seen[id] = name
	}

	// Verify count
	expectedCount := 32
	if len(ids) != expectedCount {
		t.Errorf("Expected %d MessageIds, got %d", expectedCount, len(ids))
	}
}

// TestMessageIdValues verifies specific expected values match the protocol spec
func TestMessageIdValues(t *testing.T) {
	tests := []struct {
		id    MessageId
		value uint32
		name  string
	}{
		{MessageId_ClientHello, 1, "ClientHello"},
		{MessageId_ServerHello, 2, "ServerHello"},
		{MessageId_TestSessionRequest, 3, "TestSessionRequest"},
		{MessageId_TestSessionResponse, 4, "TestSessionResponse"},
		{MessageId_JoinLobbyRequest, 5, "JoinLobbyRequest"},
		{MessageId_JoinLobbyResponse, 6, "JoinLobbyResponse"},
		{MessageId_LeaveLobbyRequest, 7, "LeaveLobbyRequest"},
		{MessageId_LobbyStateUpdate, 8, "LobbyStateUpdate"},
		{MessageId_MatchmakingRequest, 9, "MatchmakingRequest"},
		{MessageId_MatchmakingResponse, 10, "MatchmakingResponse"},
		{MessageId_MatchPrepare, 11, "MatchPrepare"},
		{MessageId_Heartbeat, 12, "Heartbeat"},
		{MessageId_HeartbeatAck, 13, "HeartbeatAck"},
		{MessageId_ErrorResponse, 14, "ErrorResponse"},
		{MessageId_DisconnectNotice, 15, "DisconnectNotice"},
		{MessageId_PlayerAction, 16, "PlayerAction"},
		{MessageId_CombatEvent, 17, "CombatEvent"},
		{MessageId_PositionUpdate, 18, "PositionUpdate"},
		{MessageId_MatchStateUpdate, 19, "MatchStateUpdate"},
		{MessageId_RoundResult, 20, "RoundResult"},
		{MessageId_MatchResult, 21, "MatchResult"},
		{MessageId_RespawnRequest, 22, "RespawnRequest"},
		{MessageId_ZoneUpdate, 23, "ZoneUpdate"},
		{MessageId_AirdropInfo, 24, "AirdropInfo"},
		{MessageId_ObjectiveUpdate, 31, "ObjectiveUpdate"}, // Fixed from 24
		{MessageId_WeaponUpgrade, 25, "WeaponUpgrade"},
		{MessageId_VehicleStateUpdate, 26, "VehicleStateUpdate"},
		{MessageId_EnterVehicleRequest, 27, "EnterVehicleRequest"},
		{MessageId_ExitVehicleRequest, 28, "ExitVehicleRequest"},
		{MessageId_BotCommand, 29, "BotCommand"},
		{MessageId_BotStateUpdate, 30, "BotStateUpdate"},
		{MessageId_Envelope, 255, "Envelope"},
	}

	for _, tc := range tests {
		if uint32(tc.id) != tc.value {
			t.Errorf("%s: expected MessageId %d, got %d", tc.name, tc.value, tc.id)
		}
	}
}

// TestProtocolVersion verifies the protocol version constant
func TestProtocolVersion(t *testing.T) {
	const expected = 1
	if ProtocolVersion != expected {
		t.Errorf("ProtocolVersion: expected %d, got %d", expected, ProtocolVersion)
	}
}