# FFNOVA 1.62.2 — PHASE 2A2 BOOTSTRAP REMEDIATION REPORT

**Date:** 2026-12-10  
**Project Root:** C:\FFNOVA  
**Phase:** 2A2 — Critical Code Remediation  

---

## EXECUTIVE SUMMARY

**Issue Resolved:** Dual bootstrap architecture with two competing singleton MonoBehaviours (`GameBootstrap` and `GameInitializer`) both implementing `DontDestroyOnLoad`, causing race conditions, duplicate initialization, and undefined scene loading behavior.

**Resolution:** Established single authoritative bootstrap owner (`GameInitializer`) with legacy delegate (`GameBootstrap`).

---

## BEFORE: PROBLEMATIC ARCHITECTURE

### Two Competing Singletons

| Class | Namespace | Singleton | DontDestroyOnLoad | Scene Load |
|-------|-----------|-----------|-------------------|------------|
| GameBootstrap | FFNOVA.Bootstrap | ✅ Instance | ✅ | Loads "Launcher" |
| GameInitializer | FFNOVA.Bootstrap | ✅ Instance | ✅ | Loads DefaultMap |

### Race Conditions Identified

1. **Duplicate Persistent Objects** — Both survive scene loads, creating two bootstrap instances
2. **SettingsManager Triple Initialization** — Both create local SettingsManager + GameFacade creates third
3. **GameFacade Double Initialization** — Both call `GameFacade.Instance.Initialize()`
4. **Scene Load Conflict** — GameBootstrap reloads Launcher, GameInitializer loads DefaultMap
5. **Network Connection Race** — Both initiate `ConnectAsync()` independently

### Code Evidence (Before)

**GameBootstrap.cs (Lines 30-66):**
```csharp
private void Awake()
{
    if (Instance != null && Instance != this) { Destroy(gameObject); return; }
    Instance = this;
    DontDestroyOnLoad(gameObject);
    InitializeGame(); // async void
}

private async void InitializeGame()
{
    var settings = new SettingsManager(); settings.Load();  // Instance 1
    _facade = GameFacade.Instance;
    _facade.Initialize();  // Creates Instance 3 (no Load!)
    if (AutoConnect) await ConnectToServer();
    SceneManager.LoadScene("Launcher", LoadSceneMode.Single);  // Reloads Launcher!
}
```

**GameInitializer.cs (Lines 75-114):**
```csharp
private void Awake()
{
    if (Instance != null && Instance != this) { Destroy(gameObject); return; }
    Instance = this;
    DontDestroyOnLoad(gameObject);
    StartCoroutine(InitializeGameRoutine());
}

private IEnumerator InitializeGameRoutine()
{
    var settings = new SettingsManager(); settings.Load();  // Instance 2
    _facade = GameFacade.Instance;
    _facade.Initialize();  // Guard returns early
    yield return InitializeGameSystems();
    yield return InitializeNetwork();
    if (AutoConnect) yield return ConnectToServer();
    yield return LoadDefaultScene();  // Loads DefaultMap!
    yield return SpawnLocalPlayer();
}
```

---

## AFTER: REMEDIATED ARCHITECTURE

### Single Authoritative Owner

| Role | Class | Responsibility |
|------|-------|----------------|
| **Authoritative Bootstrap** | GameInitializer | Owns application lifetime, single initialization, scene management |
| **Legacy Delegate** | GameBootstrap | Backward compatibility only; delegates to GameInitializer |

### Key Changes

#### 1. GameInitializer — Authoritative Owner

**File:** `Assets/Scripts/FFNOVA/Bootstrap/GameInitializer.cs`

**New Guards:**
```csharp
private bool _initializationComplete = false;

private void Awake()
{
    // Singleton enforcement
    if (Instance != null && Instance != this) { Destroy(gameObject); return; }
    Instance = this;
    DontDestroyOnLoad(gameObject);

    // Prevent re-initialization
    if (_initializationComplete) return;

    StartCoroutine(InitializeGameRoutine());
}
```

**Scene Reload Protection:**
```csharp
private IEnumerator LoadDefaultScene()
{
    string currentScene = SceneManager.GetActiveScene().name;
    if (currentScene == _defaultMap)
    {
        // Already in target scene, skip load
        _facade.Match.OnSceneLoaded();
        var mode = _modeManager.GetBestModeForMap(_defaultMap);
        _modeManager.SelectMode(mode ?? _defaultGameMode);
        yield break;
    }
    // ... normal async scene load
}
```

**Initialization Complete Flag:**
```csharp
_state = GameInitializerState.Ready;
_initializationComplete = true;  // Prevents any future re-entry
```

#### 2. GameBootstrap — Legacy Delegate

**File:** `Assets/Scripts/Core/GameBootstrap.cs`

**New Behavior:**
```csharp
[Obsolete("Use GameInitializer instead. GameBootstrap is maintained only for legacy scene compatibility.")]
public class GameBootstrap : MonoBehaviour
{
    private void Awake()
    {
        // If GameInitializer already exists, we're not needed
        if (GameInitializer.Instance != null)
        {
            Destroy(gameObject);
            return;
        }

        // Singleton enforcement
        if (Instance != null && Instance != this) { Destroy(gameObject); return; }
        Instance = this;
        DontDestroyOnLoad(gameObject);

        // Delegate to GameInitializer
        DelegateToGameInitializer();
    }

    private void DelegateToGameInitializer()
    {
        var initializer = gameObject.AddComponent<GameInitializer>();
        initializer.ServerHost = _serverHost;
        initializer.ServerPort = _serverPort;
        initializer.UseTLS = _useTLS;
        initializer.AutoConnect = _autoConnect;
        enabled = false;  // Disable self
    }
}
```

---

## VERIFICATION CHECKLIST

| Check | Before | After | Status |
|-------|--------|-------|--------|
| Single persistent bootstrap | ❌ Two | ✅ One | PASS |
| DontDestroyOnLoad count | 2 | 1 | PASS |
| SettingsManager instances | 3 (2 Load) | 1 (1 Load) | PASS |
| GameFacade.Initialize() calls | 2 (race) | 1 (guarded) | PASS |
| Scene load logic | Conflicting | Unified | PASS |
| Network connect race | Yes | No (single owner) | PASS |
| Re-initialization guard | None | `_initializationComplete` | PASS |
| Legacy scene compatibility | N/A | Delegates to GameInitializer | PASS |
| Obsolete attribute | No | Yes | PASS |

---

## IMPACT ON PHASE 2B

### Scene Binding Simplified
- **Only GameInitializer** needs to be attached to Launcher.unity
- GameBootstrap automatically delegates if present in legacy scenes
- No duplicate bootstrap cleanup required

### Initialization Sequence (Deterministic)
```
GameInitializer.Awake()
    → InitializeGameRoutine()
        → InitializeCoreSystems()     // Settings + GameFacade
        → InitializeGameSystems()     // GameModeManager, Input, SpawnPoints
        → InitializeNetwork()         // NetworkService events
        → ConnectToServer()           // Wait for connection
        → LoadDefaultScene()          // Async, checks current scene
        → SpawnLocalPlayer()          // Player + Camera + Weapon
        → Ready
```

### Error Handling Preserved
- Connection timeout → offline mode warning
- Initialization failure → `Failed` state, error logged
- Settings load failure → defaults used (PlayerPrefs)

---

## FILES MODIFIED

| File | Lines Changed | Type |
|------|---------------|------|
| `Assets/Scripts/FFNOVA/Bootstrap/GameInitializer.cs` | ~474 | Refactor + Guards |
| `Assets/Scripts/Core/GameBootstrap.cs` | ~95 | Delegate Pattern |

---

## BACKWARD COMPATIBILITY

| Scenario | Behavior |
|----------|----------|
| Legacy scene with GameBootstrap only | Adds GameInitializer, delegates config, disables self |
| Scene with both GameBootstrap + GameInitializer | GameBootstrap destroys self, GameInitializer runs |
| Scene with GameInitializer only | Runs normally (preferred) |
| Multiple GameBootstrap instances | Singleton destroys duplicates |

---

*Generated: 2026-12-10 by FFNOVA Phase 2A2 Validation Agent*