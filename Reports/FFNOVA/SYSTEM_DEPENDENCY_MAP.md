# FFNOVA 1.62.2 — SYSTEM DEPENDENCY MAP

**Audit Date:** 2026-12-10  
**Total Systems:** 41  
**Total Dependencies:** 156

---

## DEPENDENCY GRAPH (Text Representation)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FFNOVA 1.62.2 SYSTEM ARCHITECTURE                    │
└─────────────────────────────────────────────────────────────────────────────┘

BOOTSTRAP LAYER
├── GameBootstrap (MonoBehaviour)
│   ├── SettingsManager
│   ├── GameFacade
│   └── NetworkService
│
├── GameInitializer (MonoBehaviour)
│   ├── SettingsManager
│   ├── GameFacade
│   ├── GameModeManager
│   ├── MobileInputManager
│   ├── NetworkService
│   ├── SpawnPoint discovery
│   └── Player prefab instantiation
│
└── SettingsManager
    ├── PlayerPrefs (Unity)
    ├── QualitySettings (Unity)
    └── AudioListener (Unity)

CORE SERVICES LAYER
├── GameFacade (Singleton)
│   ├── NetworkService
│   ├── GameStateManager
│   ├── PlayerManager
│   ├── LobbyManager
│   ├── MatchManager
│   ├── InventoryManager
│   ├── AvatarManager
│   └── SettingsManager
│
├── GameStateManager
│   └── Events: OnPhaseChanged, OnSceneChanged
│
├── PlayerManager
│   ├── PlayerEntity (AccountId, RuntimeState, MatchPlayerState)
│   ├── Events: OnPlayerAdded, OnPlayerRemoved, OnPlayerUpdated
│   └── Thread-safe Dictionary<AccountId, PlayerEntity>
│
├── LobbyManager
│   ├── GameFacade (for NetworkService)
│   ├── Events: OnLobbyStateChanged, OnPlayerJoined, OnPlayerLeft, OnPlayerUpdated, OnMatchStarted
│   └── NetworkService.SendAsync (JoinLobbyRequest, LeaveLobbyRequest)
│
├── MatchManager
│   ├── GameFacade
│   ├── GameModeBase (polymorphic)
│   ├── Events: OnMatchPrepared, OnMatchStateChanged, OnMatchStarted, OnMatchEnded, OnRoundStarted, OnRoundEnded
│   └── NetworkService.SendAsync (PlayerAction, PositionUpdate, CombatEvent, RespawnRequest)
│
├── InventoryManager
│   ├── ItemDatabase (static)
│   ├── Events: OnItemAdded, OnItemRemoved, OnItemUpdated, OnEquipmentChanged
│   └── WeaponController (for ammo sync)
│
├── AvatarManager
│   ├── AvatarDatabase (static)
│   ├── Events: OnAvatarSelected, OnAvatarUnlocked, OnSkillUpgraded
│   └── MatchManager (for character selection)
│
└── SettingsManager
    ├── PlayerPrefs
    ├── QualitySettings
    └── AudioListener

NETWORKING LAYER
├── NetworkService
│   ├── INetworkTransport (TcpNetworkTransport)
│   ├── ProtocolSerializer
│   ├── Auto-reconnect (backoff)
│   ├── Heartbeat (15s interval)
│   ├── Events: OnStateChanged, OnError
│   └── Subscription pattern (IDisposable)
│
├── TcpNetworkTransport (implements INetworkTransport)
│   ├── TcpClient (NoDelay=true)
│   ├── SslStream (TLS)
│   ├── MessageFraming (length-prefixed)
│   ├── ByteBuffer
│   ├── ReceiveLoop (async)
│   └── Events: OnMessageReceived, OnStateChanged, OnError
│
├── ProtocolSerializer (protobuf-net)
│   ├── 30 types registered
│   ├── CompileInPlace (AOT)
│   ├── Envelope serialization
│   └── DeserializeByMessageId switch (30 cases)
│
├── MessageFraming
│   ├── 4-byte big-endian length header
│   ├── MaxMessageSize: 16MB
│   └── TryReadMessage from ByteBuffer
│
└── ByteBuffer
    ├── Dynamic resizing
    ├── Read/Write with Buffer.BlockCopy
    └── Compaction

PROTOCOL LAYER
├── Messages.cs (C#) ←→ messages.proto (Go) ←→ messageid.go (Go)
│   ├── 40 ProtoContract classes = 40 protobuf messages
│   ├── 30 MessageId values (1-30, 255) = 32 MessageId constants
│   ├── Vector3, Quaternion, TeamState (shared types)
│   ├── ErrorCodes (matching Go)
│   └── Envelope (MessageId + Payload)
│
├── MessageId Enum (C#) ↔ MessageId Constants (Go)
│   ├── 1: ClientHello
│   ├── 2: ServerHello
│   ├── 3: TestSessionRequest
│   ├── 4: TestSessionResponse
│   ├── 5: JoinLobbyRequest
│   ├── 6: JoinLobbyResponse
│   ├── 7: LeaveLobbyRequest
│   ├── 8: LobbyStateUpdate
│   ├── 9: MatchmakingRequest
│   ├── 10: MatchmakingResponse
│   ├── 11: MatchPrepare
│   ├── 12: Heartbeat
│   ├── 13: HeartbeatAck
│   ├── 14: ErrorResponse
│   ├── 15: DisconnectNotice
│   ├── 16: PlayerAction
│   ├── 17: CombatEvent
│   ├── 18: PositionUpdate
│   ├── 19: MatchStateUpdate
│   ├── 20: RoundResult
│   ├── 21: MatchResult
│   ├── 22: RespawnRequest
│   ├── 23: ZoneUpdate
│   ├── 24: AirdropInfo / ObjectiveUpdate (DUPLICATE!)
│   ├── 25: WeaponUpgrade
│   ├── 26: VehicleStateUpdate
│   ├── 27: EnterVehicleRequest
│   ├── 28: ExitVehicleRequest
│   ├── 29: BotCommand
│   ├── 30: BotStateUpdate
│   └── 255: Envelope
│
└── Protobuf Field Numbers
    ├── C#: 1-9 only (missing 0)
    ├── Go: 0-9
    └── Must match per message

GAMEPLAY LAYER
├── Movement/CharacterMotor
│   ├── CharacterController (Unity)
│   ├── Rigidbody (kinematic)
│   ├── Transform (Camera)
│   ├── Events: OnStanceChanged, OnMovementStateChanged, OnJumped, OnLanded, OnPositionUpdateRequired
│   └── Network sync thresholds
│
├── Input/MobileInputManager
│   ├── RectTransform (joysticks/buttons)
│   ├── Gyroscope
│   ├── Events: OnMoveInput, OnLookInput, OnJump, OnCrouch, OnProne, OnSprint, OnFire, OnADS, OnReload, OnInteract
│   └── Keyboard fallback
│
├── Weapons/WeaponSystem
│   ├── WeaponDatabase (static)
│   ├── 8 WeaponDefinitions
│   ├── RecoilPattern (curves + variance)
│   └── AttachmentSlot enum
│
├── Weapons/WeaponController
│   ├── CharacterMotor
│   ├── Camera
│   ├── Animator
│   ├── MuzzlePoint/ShellEjectPoint Transforms
│   ├── WeaponState (runtime)
│   ├── Events: OnFire, OnReloadStart, OnReloadComplete, OnADSStart, OnADSEnd, OnHitConfirmed, OnAmmoChanged
│   ├── Coroutines: Reload, ADS, Equip
│   └── Hit-scan with damage falloff
│
├── Vehicles/VehicleController
│   ├── VehicleDatabase (static)
│   ├── 5 VehicleDefinitions
│   └── SeatConfig array
│
├── Vehicles/VehiclePhysics
│   ├── Rigidbody
│   ├── 4 WheelColliders + Transforms
│   ├── CenterOfMass Transform
│   ├── Anti-roll bars
│   ├── Engine/TorqueCurve/Transmission
│   ├── Steering/Braking/Anti-roll
│   ├── Events: OnStateChanged, OnEngineStart, OnEngineStop, OnGearChanged, OnVehicleDestroyed
│   └── RequireComponent(Rigidbody)
│
├── AI/BotController
│   ├── NavMeshAgent
│   ├── CharacterMotor
│   ├── WeaponController
│   ├── Animator
│   ├── HeadTransform/AimTransform
│   ├── BotConfig (difficulty, personality)
│   ├── State Machine (9 states)
│   ├── Target selection/scoring
│   ├── Memory system
│   ├── Events: OnStateChanged, OnTargetAcquired, OnTargetLost, OnDamageTaken, OnDeath
│   └── RequireComponent(NavMeshAgent, CharacterMotor, WeaponController)
│
├── GameModes/GameModeBase (Abstract)
│   ├── MatchManager
│   ├── GameFacade
│   ├── MatchPrepare
│   ├── Teams/Players initialization
│   ├── Events: OnStateChanged, OnMatchEnded, OnRoundEnded, OnPlayerScoreChanged, OnPlayerKill, OnPlayerDeath
│   ├── Scoring system
│   ├── Respawn system
│   └── Win conditions (time/score/elimination)
│
├── GameModes/BattleRoyaleMode
│   ├── Zone system (shrink phases, damage)
│   ├── Airdrop system
│   ├── Loot spawning
│   ├── Events: OnZoneChanged, OnZoneWarning, OnAirdropSpawned
│   └── Win: last team/player standing
│
├── GameModes/TeamDeathmatchMode
│   ├── Score limit (50)
│   ├── Kill streaks/headshot bonus
│   ├── Respawn protection
│   └── Win: score limit or time
│
├── GameModes/ControlMode
│   ├── ControlPoint array
│   ├── Capture mechanics (5s, contested, neutral decay)
│   ├── Points/sec scoring
│   ├── ControlPoint MonoBehaviour (visuals)
│   └── Win: score limit or time
│
├── GameModes/ArmsRaceMode
│   ├── Weapon progression (7 weapons)
│   ├── Kills per weapon (2)
│   ├── Demotion on knife kill
│   ├── Events: OnWeaponUpgraded, OnWeaponDowngraded
│   └── Win: highest level at time limit
│
├── GameModes/GameModeManager
│   ├── Dictionary<GameModeType, GameModeBase>
│   ├── Auto-discovery from scene
│   ├── Map compatibility check
│   └── Factory pattern
│
├── GameModes/SpawnPoints
│   ├── PlayerSpawnPoint (team-filtered, clear-area)
│   ├── LootSpawnPoint (tier-weighted, respawn)
│   ├── VehicleSpawnPoint (max vehicles, respawn)
│   └── GameModeType validation
│
└── Core/IInteractable
    ├── InteractableBase (LoS check)
    ├── SimpleInteractable (Action callback)
    ├── DoorInteractable (animated rotation)
    ├── LootContainerInteractable (tier loot, respawn)
    └── VehicleEntryInteractable

BACKEND LAYER (Go)
├── main.go
│   ├── HTTP/WebSocket server
│   ├── Gateway
│   ├── LobbyManager
│   ├── MatchmakingManager
│   ├── Cleanup loop (30s)
│   └── Matchmaking loop (1s)
│
├── session/Session
│   ├── WebSocket connection
│   ├── Length-prefixed framing
│   ├── Envelope parsing
│   ├── Gateway routing
│   ├── Read/Write loops
│   └── Timeout handling
│
├── gateway/Gateway
│   ├── Session map (sessionID → Session)
│   ├── Player map (accountID → Session)
│   ├── LobbyManager delegation
│   ├── MatchmakingManager delegation
│   ├── Message routing (switch on MessageId)
│   └── Broadcast/SendToPlayer
│
├── lobby/LobbyManager
│   ├── Lobby CRUD
│   ├── Player management
│   ├── Host migration
│   ├── Broadcast LobbyStateUpdate
│   └── Max 50 players
│
├── matchmaking/MatchmakingManager
│   ├── Queue per gameMode
│   ├── MinPlayers match formation
│   ├── Team split
│   ├── MatchPrepare with TeamInfo
│   └── Lobby creation for match
│
├── gameplay/validation
│   ├── PositionValidator (speed/accel/jump/rotation)
│   ├── CombatValidator (fire rate/range/damage/headshot)
│   ├── MatchStateValidator (zone damage)
│   └── 60Hz position history
│
├── gameplay/handler
│   ├── Gameplay message routing
│   ├── Validation integration
│   ├── MatchManagerInterface (abstraction)
│   └── Broadcast helpers (ZoneUpdate, Airdrop, Objective, WeaponUpgrade)
│
├── database/database.go
│   ├── sqlx/PostgreSQL
│   ├── Account/Profile/Inventory/Weapon/Character
│   ├── MatchHistory/PlayerMatchStats
│   ├── Leaderboards/Friends/Clans
│   ├── Mail/Transactions/Missions/Events/AuditLog
│   └── Transaction support
│
└── database/schema.sql
    ├── 20 tables
    ├── Triggers for updated_at
    ├── Indexes for query performance
    └── Constraints for data integrity

UNITY ASSET LAYER
├── Scenes (2521)
│   ├── Launcher.unity → GameBootstrap, GameInitializer
│   ├── PVP_Paradise_Mode_BattleRoyale.unity → BattleRoyaleMode
│   ├── PVP_Sonoran_Mode_BattleRoyale.unity → BattleRoyaleMode
│   ├── PVP_Paradise_Mode_TDM.unity → TeamDeathmatchMode
│   ├── PVP_Sonoran_Mode_CS.unity → TeamDeathmatchMode
│   ├── PVP_Paradise_Mode_Control.unity → ControlMode
│   ├── PVP_Sonoran_Mode_Control.unity → ControlMode
│   ├── PVP_Sonoran_Mode_TeamArmsRace.unity → ArmsRaceMode
│   ├── PVP_Paradise_Mode_ArmsRace.unity → ArmsRaceMode
│   ├── PVP_Workshop.unity → WorkshopMode (MISSING)
│   ├── PVP_Workshop_Mode_CS.unity → WorkshopMode (MISSING)
│   ├── PVP_WaitingIsland.unity → WaitingIslandMode (MISSING)
│   ├── PVP_Paradise_Mode_ZombieGround.unity → ZombieMode (MISSING)
│   ├── PVP_Paradise_Mode_Escort.unity → EscortMode (MISSING)
│   ├── PVP_Paradise_Mode_FateRoyale.unity → FateRoyaleMode (MISSING)
│   ├── PVP_Paradise_Mode_SpeedRoyale.unity → SpeedRoyaleMode (MISSING)
│   ├── PVP_Paradise_Mode_Reaper.unity → ReaperMode (MISSING)
│   ├── PVP_Paradise_Mode_HookBrick.unity → HookBrickMode (MISSING)
│   ├── PVP_Paradise_Mode_Token.unity → TokenMode (MISSING)
│   ├── PVP_Paradise_Mode_TK.unity → TKMode (MISSING)
│   ├── PVP_Paradise_Mode_Banknote.unity → BanknoteMode (MISSING)
│   ├── PVP_Sonoran_Mode_Banknote.unity → BanknoteMode (MISSING)
│   ├── PVP_Sonoran_Mode_ADS.unity → ADSMode (MISSING)
│   ├── PVP_Paradise_Mode_TK.unity → TKMode (MISSING)
│   ├── PVP_Paradise_Mode_TDM.unity → TeamDeathmatchMode
│   ├── PVP_Paradise_Mode_Reaper.unity → ReaperMode (MISSING)
│   ├── PVP_Paradise_Mode_HookBrick.unity → HookBrickMode (MISSING)
│   ├── PVP_Paradise_Mode_FateRoyale.unity → FateRoyaleMode (MISSING)
│   ├── PVP_Paradise_Mode_Escort.unity → EscortMode (MISSING)
│   └── 40+ other scenes
│
├── Prefabs (4409)
│   ├── Player (MISSING)
│   ├── Weapons (MISSING)
│   ├── Vehicles (MISSING)
│   ├── Bots (MISSING)
│   ├── Loot (MISSING)
│   └── UI (MISSING)
│
├── Resources (22,988 files)
│   ├── 4,471 .asset (ScriptableObject instances)
│   ├── 4,251 .prefab
│   ├── 1,024 .ogg (audio)
│   ├── 693 .bytes (config)
│   ├── 279 .shader
│   └── 183 .png
│
├── ScriptableObject Assets (to create)
│   ├── WeaponDefinition (8) → from WeaponSystem.cs
│   ├── ItemDefinition (50+) → from InventoryManager.cs + .bytes configs
│   ├── AvatarData (8) → from AvatarManager.cs + Avatar/ folder
│   ├── VehicleDefinition (5) → from VehicleController.cs
│   ├── BotConfig (6) → from BotController.cs
│   ├── GameModeConfig (4) → from GameMode classes
│   ├── LootTable (10+) → from .bytes configs
│   └── SpawnPointConfig (50+) → from scene spawn points
│
└── Native Binaries (ARMv7)
    ├── libil2cpp.so (65.4 MB) - Game logic
    ├── libunity.so (14.3 MB) - Unity engine
    ├── libanogs.so (3.2 MB) - Anti-cheat
    ├── libanort.so (0.5 MB) - Anti-reversing
    ├── libyoume_voice_engine.so (2.1 MB) - Voice chat
    ├── libFirebaseCppApp.so (2.1 MB) - Firebase Core
    ├── libcrashmonitor.so (0.1 MB) - Crash reporting
    ├── libfreetype.so (0.9 MB) - Font rendering
    └── libharfbuzz.so (2.0 MB) - Text shaping

---

## CRITICAL DEPENDENCY CHAINS

### Chain 1: Bootstrap → Network → Gameplay
```
GameBootstrap → SettingsManager → GameFacade → NetworkService → TcpNetworkTransport
                                                              ↓
GameInitializer → GameFacade → NetworkService → ConnectAsync → Server
                                                              ↓
                    MatchManager ← GameFacade ← ServerHello → GameStateManager
                                                              ↓
                    GameModeManager → SelectMode → GameModeBase → StartMatch
```

### Chain 2: Player Input → Movement → Network
```
MobileInputManager.OnMoveInput → CharacterMotor.SetMoveInput
MobileInputManager.OnLookInput → CharacterMotor.SetLookInput
MobileInputManager.OnFire → WeaponController.SetTriggerHeld
MobileInputManager.OnADS → WeaponController.StartADS/StopADS
MobileInputManager.OnReload → WeaponController.StartReloadPublic
MobileInputManager.OnInteract → WeaponController.Interact
                                                              ↓
CharacterMotor.OnPositionUpdateRequired → MatchManager.SendPositionUpdateAsync
                                                              ↓
                    NetworkService.SendAsync → TcpNetworkTransport → Server
```

### Chain 3: Combat → Validation → Database
```
WeaponController.Fire → Hit-scan → OnHitConfirmed
                                                              ↓
                    MatchManager.SendCombatEventAsync → NetworkService
                                                              ↓
                    Server: Gateway → GameplayHandler → CombatValidator
                                                              ↓
                    Valid → MatchManager.ProcessCombatEvent → PlayerState update
                                                              ↓
                    Database: PlayerMatchStats, Transactions (if reward)
```

### Chain 4: Game Mode → Match → Persistence
```
MatchPrepare → GameModeManager.SelectMode → GameModeBase.Initialize
                                                              ↓
                    GameModeBase.StartMatch → GameStateManager.SetPhase(InGame)
                                                              ↓
                    GameModeBase.OnPlayerKill/OnObjectiveComplete
                                                              ↓
                    GameModeBase.CheckWinConditions → EndMatch
                                                              ↓
                    MatchResult → Database: MatchHistory + PlayerMatchStats
                                                              ↓
                    Leaderboard update → LeaderboardEntry
```

### Chain 5: Bot AI → Gameplay
```
BotController.Update → UpdateSensors → UpdateMemory → MakeDecisions
                                                              ↓
                    ExecuteBehavior (Patrol/Chase/Attack/Search/Cover/Reload/Flee)
                                                              ↓
                    AimAtTarget → WeaponController.SetTriggerHeld
                                                              ↓
                    CharacterMotor.RequestStance (Sprint/Crouch)
                                                              ↓
                    NavMeshAgent.SetDestination → CharacterMotor movement
```

---

## CIRCULAR DEPENDENCIES (None Detected)
All dependencies are acyclic. The architecture follows strict layering:
Bootstrap → Core → Networking → Protocol → Gameplay → Backend

---

## EXTERNAL DEPENDENCIES

| Dependency | Version | Location | Purpose |
|------------|---------|----------|---------|
| Unity Engine | 2018.4.11f1 | ProjectSettings/ProjectVersion.txt | Game engine |
| protobuf-net | 3.x | Packages/manifest.json | Serialization |
| sqlx | v1.4.0 | Backend/Server/go.mod | Go database |
| pgx/v5 | v5.13.0 | Backend/Server/go.mod | PostgreSQL driver |
| gorilla/websocket | v1.5.x | Backend/Server/go.mod | WebSocket |
| google.golang.org/protobuf | v1.36.x | Backend/protocol/go.mod | Protobuf |
| uuid | v1.6.x | Backend/Server/go.mod | UUID generation |

---

## BUILD ORDER (Unity)
1. **Protocol** (Messages.cs, ProtocolSerializer.cs) - no dependencies
2. **Core** (SettingsManager, GameStateManager, PlayerManager, InventoryManager, AvatarManager) - depends on Protocol
3. **Networking** (INetworkTransport, TcpNetworkTransport, ByteBuffer, MessageFraming, NetworkService) - depends on Protocol
4. **Core Facade** (GameFacade, GameBootstrap, LobbyManager, MatchManager) - depends on Core + Networking
5. **Movement** (CharacterMotor) - depends on Core
6. **Input** (MobileInputManager) - depends on Core
7. **Weapons** (WeaponSystem, WeaponController) - depends on Core + Movement
8. **Vehicles** (VehicleController, VehiclePhysics) - depends on Core + Movement
9. **AI** (BotController) - depends on Core + Movement + Weapons + Navigation
10. **GameModes** (GameModeBase, BattleRoyale, TDM, Control, ArmsRace, GameModeManager, SpawnPoints) - depends on Core + all gameplay
11. **Bootstrap** (GameInitializer, IInteractable) - depends on all above
12. **Scenes/Prefabs** - depends on all MonoBehaviours

---

## RUNTIME INITIALIZATION ORDER
1. `GameBootstrap.Awake()` → `GameBootstrap.InitializeGame()`
2. `SettingsManager.Load()` → `GameFacade.Initialize()`
3. `GameFacade.Initialize()` → Creates all core services
4. `GameFacade.ConnectAsync()` → `NetworkService.ConnectAsync()`
5. `TcpNetworkTransport.ConnectAsync()` → TCP + TLS handshake
6. `ServerHello` received → `GameFacade.OnServerHello()` → SessionToken stored
7. `GameInitializer.InitializeGameRoutine()` → CoreSystems → GameSystems → Network → Scene → Player
8. `SceneManager.LoadScene("Launcher")` → Launcher scene loaded
9. `GameModeManager.SelectMode()` → Appropriate GameModeBase
10. `GameModeBase.StartMatch()` → Spawn players, start gameplay loop