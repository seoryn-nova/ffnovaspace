package gameplay

import (
	"log"

	"ffnova/backend/protocol"
	"ffnova/backend/server/session"

	"google.golang.org/protobuf/proto"
)

type GameplayHandler struct {
	positionValidator *PositionValidator
	combatValidator   *CombatValidator
	matchValidator    *MatchStateValidator
	matchManager      MatchManagerInterface
}

type MatchManagerInterface interface {
	GetMatch(matchID string) *MatchState
	GetPlayerState(matchID string, accountID uint64) *PlayerState
	UpdatePlayerPosition(matchID string, accountID uint64, pos Vector3, rot Quaternion, vel Vector3, state int32, stance int32)
	ProcessCombatEvent(matchID string, event *protocol.CombatEvent) (bool, string, float64)
	ProcessPlayerAction(matchID string, accountID uint64, action *protocol.PlayerAction)
	RespawnPlayer(matchID string, accountID uint64, pos Vector3, rot Quaternion)
	BroadcastToMatch(matchID string, msgID protocol.MessageId, pb proto.Message)
	SendToPlayer(accountID uint64, msgID protocol.MessageId, pb proto.Message)
}

type MatchState struct {
	MatchID          string
	Phase            int32
	ZoneCenter       Vector3
	ZoneRadius       float64
	ZoneDamage       float64
	ZonePhase        int32
	ControlPoints    map[int32]*ControlPointState
}

type PlayerState struct {
	AccountID    uint64
	MatchID      string
	TeamIndex    int32
	Health       float64
	MaxHealth    float64
	IsAlive      bool
	CurrentWeapon string
	Position     Vector3
	Rotation     Quaternion
}

type ControlPointState struct {
	PointIndex       int32
	OwnerTeamID      uint64
	CaptureProgress  float32
	IsContested      bool
	CapturingPlayers []uint64
}

func vector3FromProto(value *protocol.Vector3) Vector3 {
	if value == nil {
		return Vector3{}
	}
	return Vector3{X: value.X, Y: value.Y, Z: value.Z}
}

func quaternionFromProto(value *protocol.Quaternion) Quaternion {
	if value == nil {
		return Quaternion{}
	}
	return Quaternion{X: value.X, Y: value.Y, Z: value.Z, W: value.W}
}

func vector3ToProto(value Vector3) *protocol.Vector3 {
	return &protocol.Vector3{X: value.X, Y: value.Y, Z: value.Z}
}

func quaternionToProto(value Quaternion) *protocol.Quaternion {
	return &protocol.Quaternion{X: value.X, Y: value.Y, Z: value.Z, W: value.W}
}

func NewGameplayHandler(matchManager MatchManagerInterface) *GameplayHandler {
	return &GameplayHandler{
		positionValidator: NewPositionValidator(),
		combatValidator:   NewCombatValidator(),
		matchValidator:    NewMatchStateValidator(),
		matchManager:      matchManager,
	}
}

func (h *GameplayHandler) HandleMessage(sessionID string, sess *session.Session, msgID protocol.MessageId, payload []byte) {
	player := sess.Player()
	if player.AccountID == 0 {
		h.sendError(sess, protocol.ErrorCode_AuthenticationFailed, "Not authenticated", "no_account")
		return
	}

	switch msgID {
	case protocol.MessageId_PlayerAction:
		h.handlePlayerAction(player, payload)
	case protocol.MessageId_CombatEvent:
		h.handleCombatEvent(player, payload)
	case protocol.MessageId_PositionUpdate:
		h.handlePositionUpdate(player, payload)
	case protocol.MessageId_EnterVehicleRequest:
		h.handleEnterVehicle(player, payload)
	case protocol.MessageId_ExitVehicleRequest:
		h.handleExitVehicle(player, payload)
	case protocol.MessageId_RespawnRequest:
		h.handleRespawnRequest(player, payload)
	default:
		log.Printf("GameplayHandler: unknown message ID %d from player %d", msgID, player.AccountID)
		h.sendError(sess, protocol.ErrorCode_Unknown, "Unknown gameplay message type", "")
	}
}

func (h *GameplayHandler) handlePlayerAction(player *session.PlayerState, payload []byte) {
	var action protocol.PlayerAction
	if err := proto.Unmarshal(payload, &action); err != nil {
		log.Printf("GameplayHandler: invalid PlayerAction: %v", err)
		return
	}

	match := h.matchManager.GetMatch(player.MatchID)
	if match == nil {
		return
	}

	playerState := h.matchManager.GetPlayerState(player.MatchID, player.AccountID)
	if playerState == nil {
		return
	}

	h.matchManager.ProcessPlayerAction(player.MatchID, player.AccountID, &action)
}

func (h *GameplayHandler) handleCombatEvent(player *session.PlayerState, payload []byte) {
	var event protocol.CombatEvent
	if err := proto.Unmarshal(payload, &event); err != nil {
		log.Printf("GameplayHandler: invalid CombatEvent: %v", err)
		return
	}

	match := h.matchManager.GetMatch(player.MatchID)
	if match == nil {
		return
	}

	// Validate combat event
	hitPos := vector3FromProto(event.HitPosition)
	valid, reason, clampedDamage := h.combatValidator.ValidateShot(
		player.AccountID,
		"", // Would need weapon ID from event
		hitPos,
		float64(event.Damage),
		event.IsHeadshot,
		0, // Would need distance calculation
	)

	if !valid {
		log.Printf("GameplayHandler: combat validation failed for player %d: %s", player.AccountID, reason)
		h.sendCheatDetection(player.AccountID, reason)
		return
	}

	// Validate hit
	valid, reason = h.combatValidator.ValidateHit(
		player.AccountID,
		event.TargetId,
		"",
		hitPos,
		Vector3{}, // hit normal
		event.IsHeadshot,
	)

	if !valid {
		log.Printf("GameplayHandler: hit validation failed for player %d: %s", player.AccountID, reason)
		h.sendCheatDetection(player.AccountID, reason)
		return
	}

	// Update event with validated damage
	event.Damage = float32(clampedDamage)

	// Process validated combat event
	h.matchManager.ProcessCombatEvent(player.MatchID, &event)
}

func (h *GameplayHandler) handlePositionUpdate(player *session.PlayerState, payload []byte) {
	var update protocol.PositionUpdate
	if err := proto.Unmarshal(payload, &update); err != nil {
		log.Printf("GameplayHandler: invalid PositionUpdate: %v", err)
		return
	}

	match := h.matchManager.GetMatch(player.MatchID)
	if match == nil {
		return
	}

	// Validate movement
	pos := vector3FromProto(update.Position)
	rot := quaternionFromProto(update.Rotation)
	vel := vector3FromProto(update.Velocity)

	valid, reason := h.positionValidator.ValidateUpdate(
		player.AccountID,
		pos,
		rot,
		vel,
		PlayerMovementState(update.MovementState),
		PlayerStance(update.Stance),
	)

	if !valid {
		log.Printf("GameplayHandler: position validation failed for player %d: %s", player.AccountID, reason)
		h.sendCheatDetection(player.AccountID, reason)
		// Could send correction back to client
		return
	}

	// Check zone damage (Battle Royale)
	damage, inZone := h.matchValidator.ValidateZoneDamage(player.AccountID, pos)
	if inZone && damage > 0 {
		// Apply zone damage
		// h.matchManager.ApplyDamage(player.MatchID, player.AccountID, damage, 0, "zone")
	}

	// Update match manager with validated position
	h.matchManager.UpdatePlayerPosition(
		player.MatchID,
		player.AccountID,
		pos,
		rot,
		vel,
		update.MovementState,
		update.Stance,
	)
}

func (h *GameplayHandler) handleEnterVehicle(player *session.PlayerState, payload []byte) {
	var req protocol.EnterVehicleRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		return
	}

	// TODO: Implement vehicle entry validation
	h.matchManager.ProcessPlayerAction(player.MatchID, player.AccountID, &protocol.PlayerAction{
		Type: protocol.PlayerAction_EnterVehicle,
	})
}

func (h *GameplayHandler) handleExitVehicle(player *session.PlayerState, payload []byte) {
	var req protocol.ExitVehicleRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		return
	}

	// TODO: Implement vehicle exit validation
	h.matchManager.ProcessPlayerAction(player.MatchID, player.AccountID, &protocol.PlayerAction{
		Type: protocol.PlayerAction_ExitVehicle,
	})
}

func (h *GameplayHandler) handleRespawnRequest(player *session.PlayerState, payload []byte) {
	var req protocol.RespawnRequest
	if err := proto.Unmarshal(payload, &req); err != nil {
		return
	}

	position := vector3FromProto(req.Position)
	rotation := quaternionFromProto(req.Rotation)
	h.matchManager.RespawnPlayer(player.MatchID, player.AccountID, position, rotation)
}

func (h *GameplayHandler) sendError(sess *session.Session, code protocol.ErrorCode, message, context string) {
	resp := &protocol.ErrorResponse{
		ErrorCode: int32(code),
		Message:   message,
		Fatal:     code == protocol.ErrorCode_InternalServerError,
		Context:   context,
	}
	sess.Send(protocol.MessageId_ErrorResponse, resp)
}

func (h *GameplayHandler) sendCheatDetection(accountID uint64, reason string) {
	// Log for anti-cheat system
	log.Printf("CHEAT DETECTED: account=%d reason=%s", accountID, reason)

	// Could send disconnect notice
	// sess.Send(protocol.MessageId_DisconnectNotice, &protocol.DisconnectNotice{
	//     ReasonCode: int32(protocol.ErrorCode_CheatDetected),
	//     Message:    "Cheat detected: " + reason,
	// })
}

func (h *GameplayHandler) BroadcastMatchState(matchID string, state *protocol.MatchStateUpdate) {
	h.matchManager.BroadcastToMatch(matchID, protocol.MessageId_MatchStateUpdate, state)
}

func (h *GameplayHandler) BroadcastZoneUpdate(matchID string, center Vector3, radius float64, phase int32, warning bool, nextCenter Vector3, nextRadius float64) {
	update := &protocol.ZoneUpdate{
		Center:      vector3ToProto(center),
		Radius:      float32(radius),
		Phase:       phase,
		Warning:     warning,
		NextCenter:  vector3ToProto(nextCenter),
		NextRadius:  float32(nextRadius),
	}
	h.matchManager.BroadcastToMatch(matchID, protocol.MessageId_ZoneUpdate, update)
}

func (h *GameplayHandler) BroadcastAirdrop(matchID string, airdrop *protocol.AirdropInfo) {
	h.matchManager.BroadcastToMatch(matchID, protocol.MessageId_AirdropInfo, airdrop)
}

func (h *GameplayHandler) BroadcastObjectiveUpdate(matchID string, update *protocol.ObjectiveUpdate) {
	h.matchManager.BroadcastToMatch(matchID, protocol.MessageId_ObjectiveUpdate, update)
}

func (h *GameplayHandler) SendWeaponUpgrade(accountID uint64, level int32, weaponID string) {
	upgrade := &protocol.WeaponUpgrade{
		AccountId: accountID,
		Level:     level,
		WeaponId:  weaponID,
	}
	h.matchManager.SendToPlayer(accountID, protocol.MessageId_WeaponUpgrade, upgrade)
}