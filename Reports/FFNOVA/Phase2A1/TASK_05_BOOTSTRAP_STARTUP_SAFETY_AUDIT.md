# FFNOVA 1.62.2 — PHASE 2A1 TASK 5: BOOTSTRAP STARTUP SEQUENCE SAFETY AUDIT

**Date:** 2026-12-10  
**Project Root:** C:\FFNOVA  
**Phase:** 2A1 — Forensic Validation  

---

## EXECUTIVE SUMMARY

**CRITICAL FINDING: Dual Bootstrap Architecture Exists** — Two separate bootstrap MonoBehaviours (`GameBootstrap` and `GameInitializer`) both implement singleton patterns with `DontDestroyOnLoad` and both initialize `SettingsManager` and `GameFacade` independently. This creates **race conditions, duplicate initialization, and undefined behavior** when both exist in the same scene.

**Recommendation:** Choose ONE bootstrap path and remove the other before Phase 2B scene binding.

---

## BOOTSTRAP ARCHITECTURE COMPARISON

### GameBootstrap (Core/GameBootstrap.cs)
**Location:** `Assets/Scripts/Core/GameBootstrap.cs`  
**Namespace:** `FFNOVA.Bootstrap`  
**Lines:** 158  
**Methods:** 6  

```csharp
public class GameBootstrap : MonoBehaviour
{
    private void Awake()
    {
        // Singleton enforcement
        if (Instance != null && Instance != this) { Destroy(gameObject); return; }
        Instance = this;
        DontDestroyOnLoad(gameObject);
        InitializeGame();
    }

    private async void InitializeGame()
    {
        // 1. SettingsManager created and loaded
        var settings = new SettingsManager();
        settings.Load();

        // 2. GameFacade created and initialized
        _facade = GameFacade.Instance;
        _facade.Initialize();  // Creates ANOTHER SettingsManager internally!

        // 3. Apply frame rate
        Application.targetFrameRate = settings.FrameRateCap;

        // 4. Auto-connect
        if (AutoConnect) await ConnectToServer();

        // 5. Load Launcher scene (again!)
        SceneManager.LoadScene("Launcher", LoadSceneMode.Single);
    }
}
```

### GameInitializer (FFNOVA/Bootstrap/GameInitializer.cs)
**Location:** `Assets/Scripts/FFNOVA/Bootstrap/GameInitializer.cs`  
**Namespace:** `FFNOVA.Bootstrap`  
**Lines:** 474  
**Methods:** 30  

```csharp
public class GameInitializer : MonoBehaviour
{
    private void Awake()
    {
        // Singleton enforcement
        if (Instance != null && Instance != this) { Destroy(gameObject); return; }
        Instance = this;
        DontDestroyOnLoad(gameObject);
        StartCoroutine(InitializeGameRoutine());
    }

    private IEnumerator InitializeGameRoutine()
    {
        // 1. SettingsManager created and loaded
        var settings = new SettingsManager();
        settings.Load();

        // 2. GameFacade created and initialized
        _facade = GameFacade.Instance;
        _facade.Initialize();  // Creates ANOTHER SettingsManager internally!

        // 3. Apply frame rate + quality
        Application.targetFrameRate = settings.FrameRateCap;
        QualitySettings.SetQualityLevel(settings.GraphicsQuality, true);

        // 4. Initialize game systems (GameModeManager, Input, SpawnPoints, etc.)
        yield return InitializeGameSystems();

        // 5. Initialize network
        yield return InitializeNetwork();

        // 6. Connect to server
        if (AutoConnect) yield return ConnectToServer();

        // 7. Load default map scene
        yield return LoadDefaultScene();

        // 8. Spawn local player
        yield return SpawnLocalPlayer();
    }
}
```

---

## CONFLICT ANALYSIS

### 1. Singleton Collision
Both classes use the **same singleton pattern**:
```csharp
public static GameBootstrap Instance { get; private set; }
public static GameInitializer Instance { get; private set; }
```
- Different static fields (no direct collision)
- But both call `DontDestroyOnLoad(gameObject)`
- Both expect to be the **sole bootstrap** in scene

### 2. SettingsManager Double Initialization
**GameBootstrap line 49:** `var settings = new SettingsManager(); settings.Load();`  
**GameInitializer line 126:** `var settings = new SettingsManager(); settings.Load();`  
**GameFacade.Initialize() line 48:** `Settings = new SettingsManager();` (no Load() call!)

**Result:** THREE SettingsManager instances created:
1. Bootstrap's local `settings` variable (Load() called)
2. GameInitializer's local `settings` variable (Load() called)  
3. GameFacade.Settings property (NO Load() called — uses defaults!)

### 3. GameFacade Double Initialization
**GameBootstrap line 53:** `_facade = GameFacade.Instance; _facade.Initialize();`  
**GameInitializer line 130:** `_facade = GameFacade.Instance; _facade.Initialize();`

**GameFacade.Initialize() guard:**
```csharp
public void Initialize()
{
    if (IsInitialized) return;  // Guard exists!
    // ... initialization ...
}
```
- Second call returns early ✅
- But first caller's SettingsManager reference differs from GameFacade.Settings

### 4. Scene Loading Conflict
**GameBootstrap line 66:** `SceneManager.LoadScene("Launcher", LoadSceneMode.Single);`  
**GameInitializer line 254:** `SceneManager.LoadSceneAsync(DefaultMap, LoadSceneMode.Single);`

- GameBootstrap reloads Launcher (build index 0)
- GameInitializer loads DefaultMap (e.g., "PVP_Paradise_Mode_BattleRoyale")
- **If both run:** Race condition on scene loading

### 5. Network Connection Conflict
Both initiate connection:
- GameBootstrap: `ConnectToServer()` → `_facade.ConnectAsync()`
- GameInitializer: `ConnectToServer()` → `_facade.ConnectAsync()`

**NetworkService guard:** No explicit guard against double ConnectAsync() calls.

---

## STARTUP SEQUENCE COMPARISON

| Step | GameBootstrap | GameInitializer |
|------|---------------|-----------------|
| 1 | Awake: Singleton + DontDestroyOnLoad | Awake: Singleton + DontDestroyOnLoad |
| 2 | InitializeGame() (async void) | InitializeGameRoutine() (coroutine) |
| 3 | SettingsManager.Load() | SettingsManager.Load() |
| 4 | GameFacade.Instance.Initialize() | GameFacade.Instance.Initialize() |
| 5 | Apply FrameRate | Apply FrameRate + Quality |
| 6 | ConnectToServer() | InitializeGameSystems() |
| 7 | LoadScene("Launcher") | InitializeNetwork() |
| 8 | — | ConnectToServer() |
| 9 | — | LoadScene(DefaultMap) |
| 10 | — | SpawnLocalPlayer() |

---

## RACE CONDITION SCENARIOS

### Scenario A: Both in Launcher.unity
```
Frame 1: GameBootstrap.Awake() → InitializeGame() starts
Frame 1: GameInitializer.Awake() → InitializeGameRoutine() starts
Frame 2: Both create SettingsManager (2 instances, both Load())
Frame 2: Both call GameFacade.Initialize() (2nd returns early)
Frame 3: GameBootstrap loads "Launcher" scene
Frame 3: GameInitializer loads "PVP_Paradise_..." scene
→ SCENE LOAD RACE: Undefined which wins
→ Both GameObjects survive (DontDestroyOnLoad)
→ Two bootstrap instances in memory
```

### Scenario B: Only GameBootstrap in Launcher.unity
```
GameBootstrap runs → loads Launcher scene again → GameBootstrap.Awake() runs again
→ Singleton destroys duplicate → OK but wastes frame
→ SettingsManager loaded twice (local + GameFacade)
```

### Scenario C: Only GameInitializer in Launcher.unity
```
GameInitializer runs full sequence → loads DefaultMap → spawns player
→ Clean, complete initialization
→ GameFacade.Settings never Load()'d (uses defaults)
```

---

## GAMEFACADE SETTINGS MANAGER BUG

**GameFacade.Initialize() line 48:**
```csharp
Settings = new SettingsManager();  // Creates NEW instance, NO Load()!
```

**GameFacade line 25:** `public SettingsManager Settings { get; private set; }`

**Consumers of GameFacade.Settings:**
- Any system accessing `GameFacade.Instance.Settings`
- Gets **unloaded SettingsManager** (defaults only)
- Bootstrap's loaded SettingsManager is **local variable only**, not stored

**Fix Required:** GameFacade.Initialize() must either:
1. Accept pre-loaded SettingsManager, OR
2. Call Load() on its own SettingsManager instance

---

## RECOMMENDED RESOLUTION

### Option 1: Use GameInitializer ONLY (Recommended)
**Rationale:** GameInitializer is more complete (game systems, player spawning, scene management)

**Actions:**
1. Remove GameBootstrap from Launcher.unity
2. Fix GameFacade.Initialize() to Load() SettingsManager
3. Attach only GameInitializer to Launcher.unity

### Option 2: Use GameBootstrap ONLY
**Rationale:** Simpler, matches original COW architecture

**Actions:**
1. Remove GameInitializer
2. Extend GameBootstrap with game system initialization
3. Fix GameFacade.Settings.Load() issue

### Option 3: Merge into Single Bootstrap
**Rationale:** Best of both worlds

**Actions:**
1. Create new `GameBootstrap.cs` combining both
2. Remove both old files
3. Single initialization path

---

## VALIDATION CHECKLIST

| Check | GameBootstrap | GameInitializer | Status |
|-------|---------------|-----------------|--------|
| Singleton Pattern | ✅ | ✅ | Both correct |
| DontDestroyOnLoad | ✅ | ✅ | Both correct |
| SettingsManager.Load() | ✅ (local) | ✅ (local) | Both correct |
| GameFacade.Initialize() | ✅ | ✅ | Guard works |
| GameFacade.Settings.Load() | ❌ Missing | ❌ Missing | **BUG** |
| Scene Load Logic | Reloads Launcher | Loads Game Map | **CONFLICT** |
| Network Connect | ✅ | ✅ | Both work |
| Game Systems Init | ❌ Missing | ✅ Complete | GameInitializer wins |
| Player Spawning | ❌ Missing | ✅ Complete | GameInitializer wins |
| Coroutine vs Async | async void | IEnumerator | GameInitializer safer |

---

## PHASE 2B BINDING DECISION

**MANDATORY:** Choose ONE bootstrap before binding Launcher.unity.

**Recommended: GameInitializer** because:
1. Complete initialization sequence (systems → network → scene → player)
2. Coroutine-based (safer than async void in Awake)
3. Includes game system initialization (GameModeManager, Input, SpawnPoints)
4. Includes player spawning logic
5. Handles scene loading properly (async, with progress)

**Required Fixes for GameInitializer:**
1. Fix GameFacade.Settings.Load() in GameFacade.Initialize()
2. Ensure SettingsManager created in GameFacade is the one that gets Load()'d
3. Remove GameBootstrap.cs or mark as [Obsolete]

---

## VALIDATION GATE

| Safety Check | Status | Blocker |
|--------------|--------|---------|
| Single bootstrap in scene | ❌ FAIL | Two exist |
| SettingsManager loaded once | ❌ FAIL | 3 instances created |
| GameFacade.Settings consistent | ❌ FAIL | Never Load()'d |
| No scene load race | ❌ FAIL | Both load different scenes |
| No duplicate network connect | ⚠️ UNKNOWN | No guard in NetworkService |
| Initialization order deterministic | ❌ FAIL | Race conditions |

**BOOTSTRAP SAFETY: FAIL** — Must resolve dual bootstrap before Phase 2B.

---

## NEXT STEPS

1. **Decision:** Select GameInitializer as canonical bootstrap
2. **Fix GameFacade:** Ensure SettingsManager.Load() called on GameFacade.Settings
3. **Remove GameBootstrap** from project (or move to archive)
4. **Bind GameInitializer** to Launcher.unity (single instance)
5. **Test:** Verify single initialization, Settings loaded, scene loads correctly

---

*Generated: 2026-12-10 by FFNOVA Phase 2A1 Validation Agent*