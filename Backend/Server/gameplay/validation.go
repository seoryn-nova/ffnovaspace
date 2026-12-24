package gameplay

import (
	"log"
	"math"
	"time"

)

const (
	// Movement validation
	MaxPlayerSpeed        = 15.0     // m/s (sprint max)
	MaxPlayerAcceleration = 50.0     // m/s²
	MaxJumpHeight         = 3.0      // meters
	MaxTeleportDistance   = 10.0     // meters per update
	PositionHistorySize   = 60       // Keep 1 second at 60Hz

	// Combat validation
	MaxFireRateTolerance   = 0.1      // seconds
	MaxDamagePerShot       = 200.0    // Max damage per hit
	MaxHeadshotMultiplier  = 3.0
	MaxRangeTolerance      = 5.0      // meters
	MaxPenetrationCount    = 3
	MaxHitAngleDeviation   = 45.0     // degrees

	// Anti-cheat
	MaxPositionDeviation   = 2.0      // meters from server prediction
	MaxRotationDeviation   = 30.0     // degrees
	SpeedHackThreshold     = 1.5      // multiplier
	FlyHackThreshold       = 5.0      // meters above ground
	NoClipThreshold        = 0.5      // meters inside walls
)

// PositionValidator validates player movement
type PositionValidator struct {
	history map[uint64]*PositionHistory
}

type PositionHistory struct {
	positions []TimestampedPosition
	maxSize   int
}

// Vector3 and Quaternion are lightweight gameplay-domain values. Never store or
// pass generated protobuf messages by value because protobuf messages contain
// internal synchronization state and must be treated as pointer-owned objects.
type Vector3 struct {
	X float32
	Y float32
	Z float32
}

type Quaternion struct {
	X float32
	Y float32
	Z float32
	W float32
}

type TimestampedPosition struct {
	Position  Vector3
	Rotation  Quaternion
	Velocity  Vector3
	Timestamp int64 // Unix millis
	State     PlayerMovementState
	Stance    PlayerStance
}

type PlayerMovementState int
type PlayerStance int

// These reconstructed enum values are provisional until checked against
// the recovered 1.62.2 client enum definitions. Keep them centralized so
// they can be replaced without changing validation logic.
const (
	PlayerMovementState_Idle PlayerMovementState = iota
	PlayerMovementState_Walk
	PlayerMovementState_Run
	PlayerMovementState_Jump
)

const (
	PlayerStance_Walk PlayerStance = iota
	PlayerStance_Run
	PlayerStance_Sprint
	PlayerStance_Crouch
	PlayerStance_Prone
)

func NewPositionValidator() *PositionValidator {
	return &PositionValidator{
		history: make(map[uint64]*PositionHistory),
	}
}

func (v *PositionValidator) ValidateUpdate(accountID uint64, pos Vector3, rot Quaternion, vel Vector3, state PlayerMovementState, stance PlayerStance) (bool, string) {
	hist, exists := v.history[accountID]
	if !exists {
		hist = &PositionHistory{
			positions: make([]TimestampedPosition, 0, PositionHistorySize),
			maxSize:   PositionHistorySize,
		}
		v.history[accountID] = hist
	}

	now := time.Now().UnixMilli()

	// First position - always accept
	if len(hist.positions) == 0 {
		hist.positions = append(hist.positions, TimestampedPosition{
			Position:  pos,
			Rotation:  rot,
			Velocity:  vel,
			Timestamp: now,
			State:     state,
			Stance:    stance,
		})
		return true, ""
	}

	last := hist.positions[len(hist.positions)-1]
	dt := float64(now-last.Timestamp) / 1000.0
	if dt <= 0 {
		dt = 1.0 / 60.0
	}

	// Calculate distance moved
	distance := vectorDistance(pos, last.Position)
	maxAllowedDistance := v.getMaxSpeed(stance) * dt * 1.2 // 20% tolerance

	if distance > maxAllowedDistance && distance > MaxTeleportDistance {
		return false, "speed_hack_detected"
	}

	// Validate acceleration
	if len(hist.positions) >= 2 {
		prev := hist.positions[len(hist.positions)-2]
		prevDt := float64(last.Timestamp-prev.Timestamp) / 1000.0
		if prevDt > 0 {
			lastSpeed := vectorDistance(last.Position, prev.Position) / prevDt
			currentSpeed := distance / dt
			acceleration := math.Abs(currentSpeed - lastSpeed) / dt
			if acceleration > MaxPlayerAcceleration {
				return false, "acceleration_hack_detected"
			}
		}
	}

	// Validate jump height
	if state == PlayerMovementState_Jump && last.State != PlayerMovementState_Jump {
		heightGain := pos.Y - last.Position.Y
		if heightGain > MaxJumpHeight {
			return false, "jump_hack_detected"
		}
	}

	// Validate rotation change
	angleDiff := quaternionAngle(rot, last.Rotation)
	maxRotChange := 720.0 * dt // 720 deg/s max
	if angleDiff > maxRotChange {
		return false, "rotation_hack_detected"
	}

	// Add to history
	hist.positions = append(hist.positions, TimestampedPosition{
		Position:  pos,
		Rotation:  rot,
		Velocity:  vel,
		Timestamp: now,
		State:     state,
		Stance:    stance,
	})

	// Trim history
	if len(hist.positions) > hist.maxSize {
		hist.positions = hist.positions[len(hist.positions)-hist.maxSize:]
	}

	return true, ""
}

func (v *PositionValidator) getMaxSpeed(stance PlayerStance) float64 {
	switch stance {
	case PlayerStance_Walk:
		return 4.0
	case PlayerStance_Run:
		return 7.0
	case PlayerStance_Sprint:
		return 10.0
	case PlayerStance_Crouch:
		return 2.0
	case PlayerStance_Prone:
		return 1.0
	default:
		return 7.0
	}
}

func (v *PositionValidator) Cleanup(accountID uint64) {
	delete(v.history, accountID)
}

// CombatValidator validates combat events
type CombatValidator struct {
	lastFireTime map[uint64]map[string]int64 // accountID -> weaponID -> timestamp
	weaponData   map[string]*WeaponValidationData
}

type WeaponValidationData struct {
	FireRate       float64 // RPM
	MaxDamage      float64
	MaxRange       float64
	BulletSpeed    float64
	HeadshotMult   float64
	MagazineSize   int
	ReloadTime     float64
}

func NewCombatValidator() *CombatValidator {
	v := &CombatValidator{
		lastFireTime: make(map[uint64]map[string]int64),
		weaponData:   make(map[string]*WeaponValidationData),
	}
	v.registerDefaultWeapons()
	return v
}

func (v *CombatValidator) registerDefaultWeapons() {
	v.weaponData["weapon_ak47"] = &WeaponValidationData{
		FireRate: 600, MaxDamage: 38, MaxRange: 200, BulletSpeed: 800, HeadshotMult: 2.0, MagazineSize: 30, ReloadTime: 2.8,
	}
	v.weaponData["weapon_m4a1"] = &WeaponValidationData{
		FireRate: 750, MaxDamage: 33, MaxRange: 200, BulletSpeed: 800, HeadshotMult: 2.0, MagazineSize: 30, ReloadTime: 2.3,
	}
	v.weaponData["weapon_awm"] = &WeaponValidationData{
		FireRate: 40, MaxDamage: 105, MaxRange: 500, BulletSpeed: 900, HeadshotMult: 2.5, MagazineSize: 5, ReloadTime: 3.5,
	}
	v.weaponData["weapon_mp40"] = &WeaponValidationData{
		FireRate: 800, MaxDamage: 26, MaxRange: 150, BulletSpeed: 400, HeadshotMult: 2.0, MagazineSize: 30, ReloadTime: 2.2,
	}
	v.weaponData["weapon_m1014"] = &WeaponValidationData{
		FireRate: 120, MaxDamage: 22, MaxRange: 30, BulletSpeed: 300, HeadshotMult: 1.5, MagazineSize: 7, ReloadTime: 0.5,
	}
	v.weaponData["weapon_deagle"] = &WeaponValidationData{
		FireRate: 200, MaxDamage: 62, MaxRange: 100, BulletSpeed: 500, HeadshotMult: 2.2, MagazineSize: 7, ReloadTime: 2.5,
	}
}

func (v *CombatValidator) ValidateShot(accountID uint64, weaponID string, hit Vector3, damage float64, isHeadshot bool, distance float64) (bool, string, float64) {
	data, ok := v.weaponData[weaponID]
	if !ok {
		// Unknown weapon - allow but log
		log.Printf("CombatValidator: unknown weapon %s", weaponID)
		return true, "", damage
	}

	now := time.Now().UnixMilli()

	// Fire rate validation
	if v.lastFireTime[accountID] == nil {
		v.lastFireTime[accountID] = make(map[string]int64)
	}
	lastFire := v.lastFireTime[accountID][weaponID]
	minInterval := int64(60000.0 / data.FireRate) // ms per shot
	if now-lastFire < minInterval-int64(MaxFireRateTolerance*1000) {
		return false, "fire_rate_exceeded", 0
	}
	v.lastFireTime[accountID][weaponID] = now

	// Range validation
	if distance > data.MaxRange+MaxRangeTolerance {
		return false, "range_exceeded", 0
	}

	// Damage validation
	maxDamage := data.MaxDamage
	if isHeadshot {
		maxDamage *= data.HeadshotMult
	}
	if maxDamage > MaxDamagePerShot {
		maxDamage = MaxDamagePerShot
	}
	if damage > maxDamage*1.1 { // 10% tolerance
		return false, "damage_hack_detected", maxDamage
	}

	// Clamp damage
	if damage > maxDamage {
		damage = maxDamage
	}

	return true, "", damage
}

func (v *CombatValidator) ValidateHit(accountID uint64, targetID uint64, weaponID string, hitPos Vector3, hitNormal Vector3, isHeadshot bool) (bool, string) {
	// Could add additional validation:
	// - Line of sight check (would need map data)
	// - Hit angle validation
	// - Penetration count
	// For now, basic validation
	return true, ""
}

func (v *CombatValidator) Cleanup(accountID uint64) {
	delete(v.lastFireTime, accountID)
}

// MatchStateValidator validates match-level state
type MatchStateValidator struct {
	matchStartTime int64
	roundStartTime int64
	zoneCenter     Vector3
	zoneRadius     float64
	zoneDamage     float64
}

func NewMatchStateValidator() *MatchStateValidator {
	return &MatchStateValidator{}
}

func (v *MatchStateValidator) SetMatchStart(timestamp int64) {
	v.matchStartTime = timestamp
}

func (v *MatchStateValidator) SetRoundStart(timestamp int64) {
	v.roundStartTime = timestamp
}

func (v *MatchStateValidator) SetZone(center Vector3, radius, damage float64) {
	v.zoneCenter = center
	v.zoneRadius = radius
	v.zoneDamage = damage
}

func (v *MatchStateValidator) ValidateZoneDamage(accountID uint64, position Vector3) (float64, bool) {
	if v.zoneRadius <= 0 {
		return 0, false
	}

	distance := vectorDistance(position, v.zoneCenter)
	if distance <= v.zoneRadius {
		return 0, false // In zone
	}

	// Outside zone - calculate damage
	excess := distance - v.zoneRadius
	damage := v.zoneDamage * math.Min(1.0, excess/100.0)
	return damage, true
}

func (v *MatchStateValidator) GetMatchElapsed() float64 {
	if v.matchStartTime == 0 {
		return 0
	}
	return float64(time.Now().UnixMilli()-v.matchStartTime) / 1000.0
}

func (v *MatchStateValidator) GetRoundElapsed() float64 {
	if v.roundStartTime == 0 {
		return 0
	}
	return float64(time.Now().UnixMilli()-v.roundStartTime) / 1000.0
}

// Geometry helpers operate on generated protobuf structs. Go forbids adding
// methods to types defined in another package.
func vectorDistance(v, other Vector3) float64 {
	dx := float64(v.X - other.X)
	dy := float64(v.Y - other.Y)
	dz := float64(v.Z - other.Z)
	return math.Sqrt(dx*dx + dy*dy + dz*dz)
}

func vectorDistance2D(v, other Vector3) float64 {
	dx := float64(v.X - other.X)
	dz := float64(v.Z - other.Z)
	return math.Sqrt(dx*dx + dz*dz)
}

func quaternionAngle(v, other Quaternion) float64 {
	dot := float64(v.X)*float64(other.X) + float64(v.Y)*float64(other.Y) +
		float64(v.Z)*float64(other.Z) + float64(v.W)*float64(other.W)
	dot = math.Max(-1.0, math.Min(1.0, dot))
	return math.Acos(dot) * 2.0 * 180.0 / math.Pi
}
