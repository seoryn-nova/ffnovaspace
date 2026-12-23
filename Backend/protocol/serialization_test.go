package protocol

import (
	"testing"

	"google.golang.org/protobuf/proto"
)

// TestClientHelloSerialization tests ClientHello marshal/unmarshal round-trip
func TestClientHelloSerialization(t *testing.T) {
	orig := &ClientHello{
		ClientVersion: "1.62.2",
		ProtocolVersion: "1",
		DeviceId: "test-device-123",
		Platform: "android",
		Capabilities: 0x01,
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded ClientHello
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.ClientVersion != orig.ClientVersion {
		t.Errorf("ClientVersion mismatch: got %s, want %s", decoded.ClientVersion, orig.ClientVersion)
	}
	if decoded.ProtocolVersion != orig.ProtocolVersion {
		t.Errorf("ProtocolVersion mismatch: got %s, want %s", decoded.ProtocolVersion, orig.ProtocolVersion)
	}
	if decoded.DeviceId != orig.DeviceId {
		t.Errorf("DeviceId mismatch: got %s, want %s", decoded.DeviceId, orig.DeviceId)
	}
	if decoded.Platform != orig.Platform {
		t.Errorf("Platform mismatch: got %s, want %s", decoded.Platform, orig.Platform)
	}
	if decoded.Capabilities != orig.Capabilities {
		t.Errorf("Capabilities mismatch: got %d, want %d", decoded.Capabilities, orig.Capabilities)
	}
}

// TestServerHelloSerialization tests ServerHello marshal/unmarshal round-trip
func TestServerHelloSerialization(t *testing.T) {
	orig := &ServerHello{
		ProtocolVersion:    1,
		SessionToken:       "token-abc123",
		ServerTime:         1234567890000,
		ServerCapabilities: 0x02,
		ServerId:           "ffnova-server-01",
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded ServerHello
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.ProtocolVersion != orig.ProtocolVersion {
		t.Errorf("ProtocolVersion mismatch")
	}
	if decoded.SessionToken != orig.SessionToken {
		t.Errorf("SessionToken mismatch")
	}
	if decoded.ServerTime != orig.ServerTime {
		t.Errorf("ServerTime mismatch")
	}
	if decoded.ServerId != orig.ServerId {
		t.Errorf("ServerId mismatch")
	}
}

// TestJoinLobbyRequestSerialization tests JoinLobbyRequest marshal/unmarshal
func TestJoinLobbyRequestSerialization(t *testing.T) {
	orig := &JoinLobbyRequest{
		LobbyCode:      "ABC123",
		LobbyId:        "lobby-uuid-456",
		CreateIfMissing: true,
		PlayerName:     "TestPlayer",
		AvatarId:       "avatar_001",
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded JoinLobbyRequest
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.LobbyCode != orig.LobbyCode {
		t.Errorf("LobbyCode mismatch")
	}
	if decoded.LobbyId != orig.LobbyId {
		t.Errorf("LobbyId mismatch")
	}
	if decoded.CreateIfMissing != orig.CreateIfMissing {
		t.Errorf("CreateIfMissing mismatch")
	}
	if decoded.PlayerName != orig.PlayerName {
		t.Errorf("PlayerName mismatch")
	}
	if decoded.AvatarId != orig.AvatarId {
		t.Errorf("AvatarId mismatch")
	}
}

// TestHeartbeatSerialization tests Heartbeat marshal/unmarshal
func TestHeartbeatSerialization(t *testing.T) {
	orig := &Heartbeat{
		Timestamp: 1234567890123,
		Sequence:  42,
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded Heartbeat
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.Timestamp != orig.Timestamp {
		t.Errorf("Timestamp mismatch")
	}
	if decoded.Sequence != orig.Sequence {
		t.Errorf("Sequence mismatch")
	}
}

// TestPositionUpdateSerialization tests PositionUpdate marshal/unmarshal
func TestPositionUpdateSerialization(t *testing.T) {
	orig := &PositionUpdate{
		AccountId:    12345,
		Position:     &Vector3{X: 100.5, Y: 50.0, Z: -200.3},
		Rotation:     &Quaternion{X: 0, Y: 0.707, Z: 0, W: 0.707},
		Velocity:     &Vector3{X: 5.0, Y: 0, Z: 0},
		MovementState: 1, // Walking
		Stance:        0, // Standing
		Timestamp:     1234567890.5,
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded PositionUpdate
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.AccountId != orig.AccountId {
		t.Errorf("AccountId mismatch")
	}
	if decoded.Position == nil || decoded.Position.X != orig.Position.X {
		t.Errorf("Position.X mismatch")
	}
	if decoded.Rotation == nil || decoded.Rotation.Y != orig.Rotation.Y {
		t.Errorf("Rotation.Y mismatch")
	}
	if decoded.MovementState != orig.MovementState {
		t.Errorf("MovementState mismatch")
	}
}

// TestCombatEventSerialization tests CombatEvent marshal/unmarshal
func TestCombatEventSerialization(t *testing.T) {
	orig := &CombatEvent{
		Type:        CombatEvent_HitConfirmed,
		AttackerId:  111,
		TargetId:    222,
		WeaponId:    3001,
		HitPosition: &Vector3{X: 10, Y: 2, Z: 5},
		Damage:      35.0,
		IsHeadshot:  true,
		Timestamp:   1234567891.0,
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded CombatEvent
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.Type != orig.Type {
		t.Errorf("Type mismatch")
	}
	if decoded.AttackerId != orig.AttackerId {
		t.Errorf("AttackerId mismatch")
	}
	if decoded.Damage != orig.Damage {
		t.Errorf("Damage mismatch")
	}
	if decoded.IsHeadshot != orig.IsHeadshot {
		t.Errorf("IsHeadshot mismatch")
	}
}

// TestObjectiveUpdateSerialization tests ObjectiveUpdate marshal/unmarshal (ID 31)
func TestObjectiveUpdateSerialization(t *testing.T) {
	orig := &ObjectiveUpdate{
		PointIndex:       3,
		OwnerTeamId:      100,
		CaptureProgress:  0.75,
		IsContested:      true,
		CapturingPlayers: []uint64{111, 222, 333},
	}

	data, err := proto.Marshal(orig)
	if err != nil {
		t.Fatalf("Marshal failed: %v", err)
	}

	var decoded ObjectiveUpdate
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Unmarshal failed: %v", err)
	}

	if decoded.PointIndex != orig.PointIndex {
		t.Errorf("PointIndex mismatch")
	}
	if decoded.OwnerTeamId != orig.OwnerTeamId {
		t.Errorf("OwnerTeamId mismatch")
	}
	if decoded.CaptureProgress != orig.CaptureProgress {
		t.Errorf("CaptureProgress mismatch")
	}
	if decoded.IsContested != orig.IsContested {
		t.Errorf("IsContested mismatch")
	}
	if len(decoded.CapturingPlayers) != len(orig.CapturingPlayers) {
		t.Errorf("CapturingPlayers length mismatch")
	}
}

// TestEnvelopeSerialization tests Envelope wrapper marshal/unmarshal
func TestEnvelopeSerialization(t *testing.T) {
	inner := &ClientHello{
		ClientVersion: "1.62.2",
		ProtocolVersion: "1",
		DeviceId: "test",
		Platform: "test",
	}

	innerData, err := proto.Marshal(inner)
	if err != nil {
		t.Fatalf("Inner marshal failed: %v", err)
	}

	envelope := &Envelope{
		MessageId: uint32(MessageId_ClientHello),
		Payload:   innerData,
	}

	data, err := proto.Marshal(envelope)
	if err != nil {
		t.Fatalf("Envelope marshal failed: %v", err)
	}

	var decoded Envelope
	if err := proto.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Envelope unmarshal failed: %v", err)
	}

	if decoded.MessageId != uint32(MessageId_ClientHello) {
		t.Errorf("Envelope MessageId mismatch: got %d, want %d", decoded.MessageId, MessageId_ClientHello)
	}

	var decodedInner ClientHello
	if err := proto.Unmarshal(decoded.Payload, &decodedInner); err != nil {
		t.Fatalf("Inner unmarshal failed: %v", err)
	}

	if decodedInner.ClientVersion != inner.ClientVersion {
		t.Errorf("Inner ClientVersion mismatch after envelope round-trip")
	}
}

// TestAllMessageTypesRoundTrip tests that all top-level message types can round-trip
func TestAllMessageTypesRoundTrip(t *testing.T) {
	testCases := []struct {
		name string
		msg  proto.Message
	}{
		{"ClientHello", &ClientHello{ClientVersion: "1.0", ProtocolVersion: "1", DeviceId: "d", Platform: "p"}},
		{"ServerHello", &ServerHello{ProtocolVersion: 1, SessionToken: "t", ServerTime: 1, ServerId: "s"}},
		{"TestSessionRequest", &TestSessionRequest{SessionType: "test"}},
		{"TestSessionResponse", &TestSessionResponse{Success: true, SessionId: "sid"}},
		{"JoinLobbyRequest", &JoinLobbyRequest{LobbyCode: "ABC", PlayerName: "Player"}},
		{"JoinLobbyResponse", &JoinLobbyResponse{Success: true, LobbyId: "lid"}},
		{"LeaveLobbyRequest", &LeaveLobbyRequest{Reason: "left"}},
		{"LobbyStateUpdate", &LobbyStateUpdate{EventType: "join"}},
		{"MatchmakingRequest", &MatchmakingRequest{GameMode: "br", PreferredMap: "paradise"}},
		{"MatchmakingResponse", &MatchmakingResponse{Success: true, MatchId: "mid"}},
		{"MatchPrepare", &MatchPrepare{MatchId: "mid", SceneName: "scene"}},
		{"Heartbeat", &Heartbeat{Timestamp: 1, Sequence: 1}},
		{"HeartbeatAck", &HeartbeatAck{OriginalTimestamp: 1, Sequence: 1, ServerTime: 2}},
		{"ErrorResponse", &ErrorResponse{ErrorCode: 1001, Message: "err"}},
		{"DisconnectNotice", &DisconnectNotice{ReasonCode: 1, Message: "bye"}},
		{"PlayerAction", &PlayerAction{Type: PlayerAction_Move, Position: &Vector3{X: 0, Y: 0, Z: 0}}},
		{"CombatEvent", &CombatEvent{Type: CombatEvent_ShotFired, AttackerId: 1, TargetId: 2, WeaponId: 100, HitPosition: &Vector3{}}},
		{"PositionUpdate", &PositionUpdate{AccountId: 1, Position: &Vector3{}, Rotation: &Quaternion{}, Velocity: &Vector3{}}},
		{"MatchStateUpdate", &MatchStateUpdate{MatchId: "mid", Phase: 1}},
		{"RoundResult", &RoundResult{RoundNumber: 1, WinningTeamId: 1}},
		{"MatchResult", &MatchResult{MatchId: "mid", WinningTeamId: 1}},
		{"RespawnRequest", &RespawnRequest{AccountId: 1, Position: &Vector3{}, Rotation: &Quaternion{}}},
		{"ZoneUpdate", &ZoneUpdate{Center: &Vector3{}, Radius: 100, Phase: 1}},
		{"AirdropInfo", &AirdropInfo{Position: &Vector3{}, SpawnTime: 1, LootTier: 1}},
		{"ObjectiveUpdate", &ObjectiveUpdate{PointIndex: 1, OwnerTeamId: 1, CaptureProgress: 0.5}},
		{"WeaponUpgrade", &WeaponUpgrade{AccountId: 1, Level: 2, WeaponId: "ak47"}},
		{"VehicleStateUpdate", &VehicleStateUpdate{VehicleId: "veh1", Position: &Vector3{}, Rotation: &Quaternion{}}},
		{"EnterVehicleRequest", &EnterVehicleRequest{AccountId: 1, VehicleId: "veh1", SeatIndex: 0}},
		{"ExitVehicleRequest", &ExitVehicleRequest{AccountId: 1, VehicleId: "veh1"}},
		{"BotCommand", &BotCommand{BotId: 1, Command: 1, TargetPosition: &Vector3{}}},
		{"BotStateUpdate", &BotStateUpdate{BotId: 1, State: 1, Position: &Vector3{}, Rotation: &Quaternion{}}},
	}

	for _, tc := range testCases {
		t.Run(tc.name, func(t *testing.T) {
			data, err := proto.Marshal(tc.msg)
			if err != nil {
				t.Fatalf("Marshal failed: %v", err)
			}

			// Create a new instance of the same type
			var decoded proto.Message
			switch tc.name {
			case "ClientHello":
				decoded = &ClientHello{}
			case "ServerHello":
				decoded = &ServerHello{}
			case "TestSessionRequest":
				decoded = &TestSessionRequest{}
			case "TestSessionResponse":
				decoded = &TestSessionResponse{}
			case "JoinLobbyRequest":
				decoded = &JoinLobbyRequest{}
			case "JoinLobbyResponse":
				decoded = &JoinLobbyResponse{}
			case "LeaveLobbyRequest":
				decoded = &LeaveLobbyRequest{}
			case "LobbyStateUpdate":
				decoded = &LobbyStateUpdate{}
			case "MatchmakingRequest":
				decoded = &MatchmakingRequest{}
			case "MatchmakingResponse":
				decoded = &MatchmakingResponse{}
			case "MatchPrepare":
				decoded = &MatchPrepare{}
			case "Heartbeat":
				decoded = &Heartbeat{}
			case "HeartbeatAck":
				decoded = &HeartbeatAck{}
			case "ErrorResponse":
				decoded = &ErrorResponse{}
			case "DisconnectNotice":
				decoded = &DisconnectNotice{}
			case "PlayerAction":
				decoded = &PlayerAction{}
			case "CombatEvent":
				decoded = &CombatEvent{}
			case "PositionUpdate":
				decoded = &PositionUpdate{}
			case "MatchStateUpdate":
				decoded = &MatchStateUpdate{}
			case "RoundResult":
				decoded = &RoundResult{}
			case "MatchResult":
				decoded = &MatchResult{}
			case "RespawnRequest":
				decoded = &RespawnRequest{}
			case "ZoneUpdate":
				decoded = &ZoneUpdate{}
			case "AirdropInfo":
				decoded = &AirdropInfo{}
			case "ObjectiveUpdate":
				decoded = &ObjectiveUpdate{}
			case "WeaponUpgrade":
				decoded = &WeaponUpgrade{}
			case "VehicleStateUpdate":
				decoded = &VehicleStateUpdate{}
			case "EnterVehicleRequest":
				decoded = &EnterVehicleRequest{}
			case "ExitVehicleRequest":
				decoded = &ExitVehicleRequest{}
			case "BotCommand":
				decoded = &BotCommand{}
			case "BotStateUpdate":
				decoded = &BotStateUpdate{}
			default:
				t.Fatalf("Unknown test case: %s", tc.name)
			}

			if err := proto.Unmarshal(data, decoded); err != nil {
				t.Fatalf("Unmarshal failed: %v", err)
			}

			// Verify they're equal by marshaling both and comparing
			reEncoded, err := proto.Marshal(decoded)
			if err != nil {
				t.Fatalf("Re-marshal failed: %v", err)
			}

			// Compare lengths as a basic check (full equality would require proto.Equal)
			if len(reEncoded) != len(data) {
				t.Errorf("Round-trip length mismatch: original %d, decoded %d", len(data), len(reEncoded))
			}
		})
	}
}

// TestInvalidPayloadHandling tests that invalid payloads are handled gracefully
func TestInvalidPayloadHandling(t *testing.T) {
	// Empty payload - protobuf accepts empty and creates zero-value struct (not an error)
	var msg ClientHello
	if err := proto.Unmarshal([]byte{}, &msg); err != nil {
		t.Errorf("Empty payload should not error, got: %v", err)
	}

	// Truncated payload
	valid := &ClientHello{ClientVersion: "1.0", ProtocolVersion: "1", DeviceId: "d", Platform: "p"}
	data, _ := proto.Marshal(valid)
	truncated := data[:len(data)/2]
	if err := proto.Unmarshal(truncated, &msg); err == nil {
		t.Error("Expected error for truncated payload, got nil")
	}

	// Corrupted payload
	corrupted := make([]byte, len(data))
	copy(corrupted, data)
	corrupted[0] ^= 0xFF // Flip bits
	if err := proto.Unmarshal(corrupted, &msg); err == nil {
		t.Error("Expected error for corrupted payload, got nil")
	}
}