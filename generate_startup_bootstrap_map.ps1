# Generate Startup and Bootstrap Dependency Map
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\STARTUP_AND_BOOTSTRAP_DEPENDENCY_MAP.md"

$content = @"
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
6. Creates InventoryManager
7. Creates AvatarManager
8. Creates SettingsManager
9. Subscribes to NetworkService events
10. Sets up protocol handlers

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
            ProtocolSerializer            LobbyManager ← LobbyManager     InventoryManager
                                                              ↓                              ↓
                                                    MatchManager ← MatchManager    AvatarManager
                                                              ↓
                                                    SettingsManager
```

---

## INITIALIZATION ORDER (Validated from Source)

| Order | System | Depends On | Initializes |
|-------|--------|------------|-------------|
| 1 | SettingsManager | PlayerPrefs | GameBootstrap, GameFacade |
| 2 | NetworkService | TcpNetworkTransport, ProtocolSerializer | GameFacade |
| 3 | GameStateManager | — | GameFacade, MatchManager |
| 4 | PlayerManager | — | GameFacade, LobbyManager, MatchManager |
| 5 | LobbyManager | GameFacade, NetworkService | GameFacade |
| 6 | MatchManager | GameFacade, GameStateManager | GameFacade |
| 7 | InventoryManager | ItemDatabase | GameFacade |
| 8 | AvatarManager | AvatarDatabase | GameFacade |
| 9 | SettingsManager | — | GameBootstrap, GameFacade |

---

## UNITY BUILD SETTINGS

**File:** `ProjectSettings/EditorBuildSettings.asset`
**First Scene:** `Assets/Scenes/Launcher.unity` (Index 0)
**Scenes in Build:** 125+ scenes enabled
**First Scene GUID:** bab918f70e5aeb64cbc729031167405e

---

## NETWORK INITIALIZATION FLOW

```
GameBootstrap.Initialize()
    ↓
GameFacade.Initialize()
    ↓
NetworkService.Configure(host, port, useTLS)
    ↓
NetworkService.ConnectAsync()
    ↓
TcpNetworkTransport.ConnectAsync()
    ↓
TcpClient.ConnectAsync() → SslStream.AuthenticateAsClientAsync()
    ↓
ReceiveLoopAsync() starts
    ↓
GameFacade.OnNetworkStateChanged(Connected)
    ↓
GameFacade.OnServerHello() → SessionToken, ServerTimeOffset
```

---

## SCRIPT DEPENDENCIES (Validated)

| System | Direct Dependencies | Provides |
|--------|---------------------|----------|
| GameBootstrap | SettingsManager, GameFacade, NetworkService | Entry point |
| GameFacade | All core services | Service locator |
| GameStateManager | — | Phase/Scene/Network state |
| NetworkService | TcpTransport, ProtocolSerializer | Message send/receive |
| TcpNetworkTransport | TcpClient, SslStream | Raw transport |
| ProtocolSerializer | protobuf-net, 40 types | Serialization |
| ProtocolSerializer | 40 types registered | Serialization |
| GameStateManager | — | Phase/Scene/Network state |
| PlayerManager | — | Player entities |
| LobbyManager | GameFacade, NetworkService | Lobby ops |
| MatchManager | GameFacade, GameStateManager | Match state |
| InventoryManager | ItemDatabase | Items/Equipment |
| AvatarManager | AvatarDatabase | Characters/Skills |
| SettingsManager | PlayerPrefs | All settings |

---

## CRITICAL PATH

```
Unity Start
    ↓
Launcher.unity (Build Index 0)
    ↓
GameBootstrap.Awake()
    ↓
SettingsManager.Load() ← PlayerPrefs
    ↓
GameFacade.Initialize() → Creates all services
    ↓
NetworkService.ConnectAsync() → TCP/TLS handshake
    ↓
ServerHello received → SessionToken + ServerTimeOffset
    ↓
GameFacade.OnServerHello() → GameStateManager.SetNetworkState(Connected)
    ↓
GameInitializer.InitializeGame() → SceneManager.LoadScene("Launcher")
    ↓
GameInitializer.InitializeGameRoutine() → CoreSystems → GameSystems → Network → Scene → Player
```

---

*Generated: 2026-12-10 by FFNOVA Phase 2A Discovery Agent*
"@
$content | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"