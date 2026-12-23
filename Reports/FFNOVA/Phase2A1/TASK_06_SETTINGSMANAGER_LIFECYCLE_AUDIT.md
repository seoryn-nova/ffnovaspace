# FFNOVA 1.62.2 — PHASE 2A1 TASK 6: SETTINGSMANAGER LIFECYCLE AUDIT

**Date:** 2026-12-10  
**Project Root:** C:\FFNOVA  
**Phase:** 2A1 — Forensic Validation  

---

## EXECUTIVE SUMMARY

**CRITICAL FINDING: SettingsManager is initialized 3 times with only 2 Load() calls, and the GameFacade's SettingsManager instance never has Load() called.** This means any system accessing `GameFacade.Instance.Settings` gets a SettingsManager with **default values only**, not the player's saved preferences from PlayerPrefs.

---

## SETTINGSMANAGER INSTANTIATION TRACE

### Instance 1: GameBootstrap Local Variable
**File:** `Core/GameBootstrap.cs`  
**Line 49:** `var settings = new SettingsManager();`  
**Line 50:** `settings.Load();` ✅  
**Line 57:** `Application.targetFrameRate = settings.FrameRateCap;` ✅  
**Scope:** Local variable in `InitializeGame()` method  
**Lifetime:** Method scope (garbage collected after method)  
**Stored:** ❌ Nowhere — not assigned to any persistent field

### Instance 2: GameInitializer Local Variable
**File:** `FFNOVA/Bootstrap/GameInitializer.cs`  
**Line 126:** `var settings = new SettingsManager();`  
**Line 127:** `settings.Load();` ✅  
**Line 134:** `Application.targetFrameRate = settings.FrameRateCap;` ✅  
**Line 135:** `QualitySettings.SetQualityLevel(settings.GraphicsQuality, true);` ✅  
**Scope:** Local variable in `InitializeCoreSystems()` coroutine  
**Lifetime:** Coroutine scope (garbage collected after)  
**Stored:** ❌ Nowhere — not assigned to any persistent field

### Instance 3: GameFacade.Settings Property
**File:** `Core/GameFacade.cs`  
**Line 25:** `public SettingsManager Settings { get; private set; }`  
**Line 48:** `Settings = new SettingsManager();` ❌ **NO Load() CALL**  
**Line 58:** `IsInitialized = true;`  
**Scope:** GameFacade singleton property  
**Lifetime:** Application lifetime (until Shutdown())  
**Stored:** ✅ In `GameFacade.Instance.Settings`  
**Accessible:** ✅ `GameFacade.Instance.Settings` from anywhere

---

## LIFECYCLE DIAGRAM

```
GameBootstrap.InitializeGame()          GameInitializer.InitializeCoreSystems()
       │                                        │
       ▼                                        ▼
┌──────────────────┐                  ┌──────────────────┐
│ new SettingsMgr() │                  │ new SettingsMgr() │
│    (Instance 1)   │                  │    (Instance 2)   │
└────────┬─────────┘                  └────────┬─────────┘
         │                                     │
         ▼                                     ▼
   settings.Load() ✅                    settings.Load() ✅
         │                                     │
         ▼                                     ▼
   Apply FrameRate ✅                    Apply FrameRate+Quality ✅
         │                                     │
         ▼                                     ▼
   (discarded)                           (discarded)
   
GameFacade.Initialize() (called by both)
       │
       ▼
┌──────────────────┐
│ new SettingsMgr() │  ← Instance 3 (PERSISTENT)
│    (Instance 3)   │
└────────┬─────────┘
         │
         ▼
   NO Load() ❌
         │
         ▼
   GameFacade.Settings = Instance 3
         │
         ▼
   All systems access Instance 3 (defaults only!)
```

---

## IMPACT ANALYSIS

### Systems Affected
Any code accessing `GameFacade.Instance.Settings` gets **unloaded defaults**:

```csharp
// Examples of broken settings access:
var graphicsQuality = GameFacade.Instance.Settings.GraphicsQuality;  // Returns 2 (default), not PlayerPrefs
var masterVolume = GameFacade.Instance.Settings.MasterVolume;      // Returns 1.0 (default), not PlayerPrefs
var lookSensitivity = GameFacade.Instance.Settings.LookSensitivity; // Returns 1.0 (default), not PlayerPrefs
```

### Specific Settings Impacted
| Category | Settings | Default | PlayerPrefs Key |
|----------|----------|---------|-----------------|
| Graphics | GraphicsQuality, FrameRateCap, VSync, Shadows, ShadowDistance, TextureQuality, AntiAliasing | 2, 60, true, true, 50f, 2, true | graphics_quality, frame_rate_cap, vsync, shadows, shadow_distance, texture_quality, anti_aliasing |
| Audio | MasterVolume, MusicVolume, SFXVolume, VoiceVolume | 1.0, 0.8, 1.0, 1.0 | master_volume, music_volume, sfx_volume, voice_volume |
| Controls | LookSensitivity, ADSSensitivity, GyroSensitivity, InvertYAxis, AutoSprint, AutoClimb, HoldToADS, TapToShoot | 1.0, 0.8, 1.0, false, true, true, false, false | look_sensitivity, ads_sensitivity, gyro_sensitivity, invert_y_axis, auto_sprint, auto_climb, hold_to_ads, tap_to_shoot |
| Gameplay | ShowDamageNumbers, ShowHitMarkers, Vibration, AutoPickup, AutoPickupRadius | true, true, true, true, 2 | show_damage_numbers, show_hit_markers, vibration, auto_pickup, auto_pickup_radius |
| HUD | HUDScale, MinimapRotation, ShowPlayerNames | 1.0, true, true | hud_scale, minimap_rotation, show_player_names |
| Network | PreferredRegion, UseMobileData | "auto", true | preferred_region, use_mobile_data |
| Language | Language | "en" | language |

### GameFacade.ApplyGraphicsSettings() / ApplyAudioSettings()
**File:** `Core/SettingsManager.cs` lines 273-291  
**Called from:** SettingsManager.Load() line 258-259 ✅ (on local instances)  
**NOT called on:** GameFacade.Settings instance ❌

```csharp
public void ApplyGraphicsSettings()
{
    QualitySettings.SetQualityLevel(GraphicsQuality, true);
    Application.targetFrameRate = FrameRateCap;
    QualitySettings.vSyncCount = VSync ? 1 : 0;
    QualitySettings.shadows = Shadows ? ShadowQuality.All : ShadowQuality.Disable;
    QualitySettings.shadowDistance = ShadowDistance;
    QualitySettings.masterTextureLimit = TextureQuality;
    QualitySettings.antiAliasing = AntiAliasing ? 4 : 0;
}

public void ApplyAudioSettings()
{
    AudioListener.volume = MasterVolume;
}
```

---

## ROOT CAUSE

### GameFacade.Initialize() Design Flaw
```csharp
public void Initialize()
{
    if (IsInitialized) return;

    // ... create other services ...

    Settings = new SettingsManager();  // Creates instance but doesn't load!
    
    // ... rest of init ...
}
```

**Missing:** `Settings.Load();` after creation.

### Bootstrap Design Flaw
Both bootstraps create **local SettingsManager instances**, load them, apply some settings, then discard them. They don't pass the loaded instance to GameFacade.

---

## FIX OPTIONS

### Option A: Fix GameFacade.Initialize() (Minimal)
```csharp
public void Initialize()
{
    if (IsInitialized) return;

    // ... existing code ...
    
    Settings = new SettingsManager();
    Settings.Load();  // ADD THIS LINE
    
    // ... rest ...
}
```
**Pros:** Single line fix  
**Cons:** Bootstrap's local instances still wasted; double Load() if bootstrap runs first

### Option B: Pass SettingsManager to GameFacade (Clean)
```csharp
// In GameFacade:
public void Initialize(SettingsManager settings = null)
{
    if (IsInitialized) return;
    
    Settings = settings ?? new SettingsManager();
    if (settings == null) Settings.Load();
    
    // ...
}

// In GameBootstrap:
var settings = new SettingsManager();
settings.Load();
_facade = GameFacade.Instance;
_facade.Initialize(settings);  // Pass loaded instance
```

**Pros:** Single SettingsManager instance, single Load()  
**Cons:** API change, both bootstraps need update

### Option C: Lazy Load in SettingsManager Property (Lazy)
```csharp
private SettingsManager _settings;
public SettingsManager Settings 
{ 
    get 
    { 
        if (_settings == null) 
        { 
            _settings = new SettingsManager(); 
            _settings.Load(); 
        } 
        return _settings; 
    } 
}
```
**Pros:** Transparent fix, no API changes  
**Cons:** Hidden behavior, potential thread safety issues

---

## RECOMMENDED FIX: Option B (Pass SettingsManager)

**Rationale:** Cleanest architecture, single source of truth, explicit dependency.

### Implementation Steps

1. **Modify GameFacade.Initialize():**
```csharp
public void Initialize(SettingsManager preloadedSettings = null)
{
    if (IsInitialized) return;

    // Create core services
    Network = new NetworkService();
    GameState = new GameStateManager();
    Players = new PlayerManager();
    Lobby = new LobbyManager(this);
    Match = new MatchManager(this);
    Inventory = new InventoryManager();
    Avatar = new AvatarManager();
    
    // Use preloaded settings or create new
    Settings = preloadedSettings ?? new SettingsManager();
    if (preloadedSettings == null) Settings.Load();

    // Subscribe to network events
    Network.OnStateChanged += OnNetworkStateChanged;
    Network.OnError += OnNetworkError;

    SetupProtocolHandlers();

    IsInitialized = true;
    UnityEngine.Debug.Log("[GameFacade] Initialized");
}
```

2. **Update GameBootstrap:**
```csharp
private async void InitializeGame()
{
    var settings = new SettingsManager();
    settings.Load();

    _facade = GameFacade.Instance;
    _facade.Initialize(settings);  // Pass loaded settings

    Application.targetFrameRate = settings.FrameRateCap;
    // ...
}
```

3. **Update GameInitializer:**
```csharp
private IEnumerator InitializeCoreSystems()
{
    var settings = new SettingsManager();
    settings.Load();

    _facade = GameFacade.Instance;
    _facade.Initialize(settings);  // Pass loaded settings

    Application.targetFrameRate = settings.FrameRateCap;
    QualitySettings.SetQualityLevel(settings.GraphicsQuality, true);
    // ...
}
```

4. **Remove duplicate SettingsManager creation** from GameFacade.Initialize()

---

## VALIDATION CHECKLIST

| Check | Current | After Fix |
|-------|---------|-----------|
| SettingsManager instances created | 3 | 1 |
| Load() called on persistent instance | 0/3 | 1/1 |
| GameFacade.Settings has player prefs | ❌ | ✅ |
| Graphics settings applied from prefs | ❌ (bootstrap only) | ✅ |
| Audio settings applied from prefs | ❌ (bootstrap only) | ✅ |
| Bootstrap local instances discarded | 2 | 0 |
| Single source of truth | ❌ | ✅ |

---

## TEST SCENARIOS (Post-Fix)

| Scenario | Expected Behavior |
|----------|-------------------|
| Fresh install (no PlayerPrefs) | All defaults used, saved to PlayerPrefs on first change |
| Returning player (PlayerPrefs exist) | All settings loaded from PlayerPrefs, applied to Unity |
| Change graphics quality in-game | PlayerPrefs updated, ApplyGraphicsSettings() called |
| Change master volume in-game | PlayerPrefs updated, ApplyAudioSettings() called |
| Game restart | Settings loaded from PlayerPrefs, applied automatically |
| ResetToDefaults() called | PlayerPrefs cleared, defaults reapplied |

---

## VALIDATION GATE

| Check | Status | Evidence |
|-------|--------|----------|
| Single SettingsManager instance | ❌ FAIL | 3 created |
| Persistent instance Load()'d | ❌ FAIL | GameFacade.Settings never Load()'d |
| PlayerPrefs read on startup | ❌ FAIL | Only bootstrap locals read |
| PlayerPrefs written on change | ✅ PASS | SettingsManager.Set() saves |
| ApplyGraphicsSettings() called | ⚠️ PARTIAL | Only on bootstrap locals |
| ApplyAudioSettings() called | ⚠️ PARTIAL | Only on bootstrap locals |

**SETTINGSMANAGER LIFECYCLE: FAIL** — Critical bug in GameFacade initialization.

---

## NEXT STEPS

1. **Implement Option B fix** in GameFacade.Initialize()
2. **Update both bootstraps** to pass loaded SettingsManager
3. **Remove local SettingsManager variables** from bootstraps (use GameFacade.Settings)
4. **Test:** Verify PlayerPrefs load/apply on startup
5. **Test:** Verify settings changes persist across restarts

---

*Generated: 2026-12-10 by FFNOVA Phase 2A1 Validation Agent*