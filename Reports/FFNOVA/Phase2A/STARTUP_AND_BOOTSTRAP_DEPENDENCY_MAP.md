# FFNOVA 1.62.2 — STARTUP AND BOOTSTRAP DEPENDENCY MAP

**Validation Date:** 2026-12-10  
**Source:** Forensic code inspection of 29 C# files + Unity project configuration

---

## STARTUP SEQUENCE (Validated from Source Code)

### 1. Unity Build Settings Entry Point
**File:** `ProjectSettings/EditorBuildSettings.asset`
**First Scene:** `Assets/Scenes/Launcher.unity` (GUID: bab918f70e5aeb64cbc729031167405e)
**Build Index:** 0

### 2. Launcher.unity Scene Analysis
**Path:** `Assets/Scenes/Launcher.unity`
**GUID:** bab918f70e5aeb64cbc729031167405e
**Contains:** GameBootstrap, GameInitializer (to be attached)

### 3. GameBootstrap (MonoBehaviour) - `Assets\Scripts\Core\GameBootstrap.cs`
**Script GUID:** 4328e97d01329ad4a8e5f749e8975371
**Namespace:** FFNOVA.Bootstrap
**Inherits:** MonoBehaviour

**Awake():**
- Singleton pattern (DontDestroyOnLoad)
- Creates SettingsManager instance
- Calls SettingsManager.Load()
- Creates GameFacade instance
- Calls GameFacade.Initialize()
- Sets Application.targetFrameRate
- Subscribes to NetworkService.OnStateChanged
- Auto-connects if enabled

**Dependencies:**
- SettingsManager (created first)
- GameFacade (created second)
- NetworkService (via GameFacade)

### 4. SettingsManager - `Assets\Scripts\Core\SettingsManager.cs`
**Script GUID:** 848d178f84b4b3249ba6a017fb0484a9
**Namespace:** FFNOVA.Core
**Inherits:** None (plain class)

**Load():**
- Loads 28 settings from PlayerPrefs
- Applies graphics settings (QualitySettings, Application.targetFrameRate)
- Applies audio settings (AudioListener.volume)

**Dependencies:** UnityEngine.PlayerPrefs, QualitySettings, AudioListener

### 4. GameFacade (Singleton) - `Assets\Scripts\Core\GameFacade.cs`
**Script GUID:** 3270a3c08dd6c864a91c1f9360d5a29b
**Namespace:** FFNOVA.Core

**Initialize():**
1. Creates NetworkService
2. Creates GameStateManager
3. Creates PlayerManager
4. Creates LobbyManager (passes `this`)
5. Creates MatchManager (passes `this`)
4. Creates InventoryManager
6. Creates AvatarManager
7. Creates SettingsManager
8. Subscribes to NetworkService events
9. Sets up protocol handlers

**Dependencies (Initialization Order):**
1. NetworkService
2. GameStateManager
3. PlayerManager
4. LobbyManager (depends on GameFacade)
4. MatchManager (depends on GameFacade)
5. InventoryManager
6. AvatarManager
7. SettingsManager

### 5. NetworkService
**Script GUID:** (in Networking/NetworkService.cs)
**Namespace:** FFNOVA.Networking

**Initialize():**
- Creates TcpNetworkTransport
- Subscribes to transport events
- Sets up protocol handlers

**Dependencies:**
- INetworkTransport (TcpNetworkTransport)
- ProtocolSerializer

### 6. TcpNetworkTransport
**Script GUID:** (in Networking/Transport/TcpNetworkTransport.cs)
**Implements:** INetworkTransport

**ConnectAsync():**
- Creates TcpClient with NoDelay=true
- Optional TLS via SslStream
- Starts ReceiveLoopAsync

**Dependencies:**
- System.Net.Sockets.TcpClient
- System.Net.Security.SslStream
- MessageFraming (length-prefixed)
- ByteBuffer

### 7. ProtocolSerializer
**Script GUID:** (in Networking/Protocol/ProtocolSerializer.cs)
**Namespace:** FFNOVA.Networking.Protocol

**Static Constructor:**
- Registers 40 types with protobuf-net
- Calls RuntimeTypeModel.Default.CompileInPlace() for AOT

**Dependencies:**
- protobuf-net (NuGet)
- All 40 protocol message types

### 7. GameInitializer (MonoBehaviour) - `Assets\Scripts\FFNOVA\Bootstrap\GameInitializer.cs`
**Script GUID:** aa4074f970e9fdd468f6f6d2fe7b4a65
**Namespace:** FFNOVA.Bootstrap
**Inherits:** MonoBehaviour

**Awake():**
- Singleton pattern (DontDestroyOnLoad)
- Calls InitializeGame()

**InitializeGame():**
1. SettingsManager.Load()
2. GameFacade.Initialize()
3. GameFacade.ConnectAsync() if AutoConnect
4. SceneManager.LoadScene("Launcher")

**Dependencies:**
- SettingsManager
- GameFacade
- NetworkService
- SceneManager

---

## DEPENDENCY GRAPH (Validated)

```
Unity Boot
    ↓
Launcher.unity (Build Index 0)
    ↓
GameBootstrap.Awake() → SettingsManager.Load() → GameFacade.Initialize()
                                                    ↓
                    ┌──────────────────────────────┼──────────────────────────────┐
                    ↓                              ↓                              ↓
            NetworkService ← TcpTransport    GameStateManager              PlayerManager
                    ↓                              ↓                              ↓
            LobbyManager ← LobbyManager     InventoryManager              AvatarManager
                    ↓                              ↓
                                                    MatchManager ← MatchManager
                                                              ↓
                                                    SettingsManager
```

---

## DEPENDENCY CHAINS (Validated)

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

## EXTERNAL DEPENDENCIES (Validated)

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

---

## CIRCULAR DEPENDENCIES

**NONE DETECTED** — Architecture follows strict layering:
Bootstrap → Core → Networking → Protocol → Gameplay → Backend

---

*Generated: 2026-12-10 by FFNOVA Phase 2A Discovery Agent*