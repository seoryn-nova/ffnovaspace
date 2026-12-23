# FFNOVA 1.62.2 — PHASE 2 EXECUTION PLAN

**Date:** 2026-12-10  
**Project Root:** C:\FFNOVA  
**Unity Version:** 2018.4.11f1  
**Target:** Free Fire 1.62.2 (OB30 era)  
**Architecture:** ARMv7 (32-bit)

---

## EXECUTIVE SUMMARY

Phase 2A (Integration Preflight) has completed the forensic discovery of the Unity project structure. This document provides a dependency-aware implementation plan for Phase 2B–2E (Unity Integration).

**Key Findings:**
- **2,521 scenes** discovered, 125+ in Build Settings
- **4,409 prefabs** discovered, 0 functional for new systems
- **29 new C# systems** implemented and compiling
- **Zero Unity integration** (0 scenes bound, 0 prefabs functional)
- **Asset import in progress** (37,097 assets, ~20-40 hours remaining)
- **Zero ScriptableObject classes** found (data in .bytes configs)

---

## DEPENDENCY-AWARE IMPLEMENTATION PLAN

### Phase 2B: Launcher & Bootstrap Integration (Week 1-2)
**Prerequisites:** Asset import complete, Unity compilation working

| Task | Dependencies | Effort | Validation |
|------|--------------|--------|------------|
| 2B.1 Bind GameBootstrap to Launcher.unity | Asset import complete | 2 hrs | GameBootstrap.Awake() runs |
| 2B.2 Bind GameInitializer to Launcher.unity | 2B.1 | 2 hrs | InitializeGameRoutine() executes |
| 2B.3 Add [SerializeField] to 29 MonoBehaviours | None | 4 hrs | Inspector shows fields |
| 2B.4 Add [RequireComponent] to 5 MonoBehaviours | 2B.3 | 2 hrs | Auto-add components |
| 2B.5 Create Player prefab | 2B.3, 2B.4 | 8 hrs | CharacterMotor + WeaponController |
| 2B.6 Create MobileInputManager UI prefab | 2B.3, 2B.4 | 8 hrs | Virtual joysticks + buttons |
| 2B.7 Bind GameBootstrap → GameInitializer → MobileInputManager | 2B.1-2B.6 | 4 hrs | Input → Movement → Network |

**Milestone 2B:** Player moves, aims, shoots in empty Launcher scene

---

### Phase 2C: Core Gameplay Systems (Week 2-3)
**Prerequisites:** Phase 2B complete

| Task | Dependencies | Effort | Validation |
|------|--------------|--------|------------|
| 2C.1 Create 8 Weapon prefabs | 2B.5 | 16 hrs | Fire/Reload/ADS works |
| 2C.2 Create 5 Vehicle prefabs | 2B.5 | 10 hrs | Enter/Exit/Drive works |
| 2C.3 Create Bot prefab | 2B.5 | 6 hrs | Patrol/Chase/Attack |
| 2C.4 Implement BattleRoyaleMode scene binding | 2B.1, 2C.1-3 | 16 hrs | Zone shrink, airdrops |
| 2C.5 Implement TeamDeathmatchMode scene binding | 2B.1, 2C.1-2 | 12 hrs | Score limit, respawn |
| 2C.6 Implement ControlMode scene binding | 2B.1, 2C.1-2 | 20 hrs | Capture points, scoring |
| 2C.7 Implement ArmsRaceMode scene binding | 2B.1, 2C.1 | 12 hrs | Weapon progression |
| 2C.8 Network integration (PositionUpdate, CombatEvent) | 2B.1, 2C.1-3 | 24 hrs | 2 clients sync |

**Milestone 2C:** 4 game modes playable in multiplayer (2+ clients)

---

### Phase 2D: AI, Vehicles & Remaining Systems (Week 3-4)
**Prerequisites:** Phase 2C complete

| Task | Dependencies | Effort | Validation |
|------|--------------|--------|------------|
| 2D.1 Bot spawning/despawning in matches | 2C.3, 2C.4 | 16 hrs | Bots join/leave match |
| 2D.2 Bot difficulty scaling | 2D.1 | 8 hrs | Config-driven difficulty |
| 2D.3 GameModeManager auto-selection | 2C.4-7 | 8 hrs | Map → Mode auto-select |
| 2D.4 Implement 14 remaining game modes | 2D.3 | 80 hrs | All 18 modes playable |
| 2D.5 Vehicle entry/exit animation | 2C.2 | 12 hrs | Smooth transitions |
| 2D.6 Passenger shooting | 2C.2 | 8 hrs | Can shoot from vehicles |

---

### Phase 2E: UI, Persistence & Polish (Week 4-5)
**Prerequisites:** Phase 2D complete

| Task | Dependencies | Effort | Validation |
|------|--------------|--------|------------|
| 2E.1 Create HUD prefab (Health/Ammo/Minimap/Killfeed) | 2C.1-3 | 24 hrs | All HUD elements visible |
| 2E.2 Main Menu / Lobby UI | 2B.1 | 20 hrs | Full menu flow |
| 2E.3 Match Results screen | 2C.4-7 | 12 hrs | Shows stats/rank |
| 2E.4 Settings Menu binding | 2B.1 | 8 hrs | All settings persist |
| 2E.5 Inventory/Weapon Customization UI | 2C.1 | 16 hrs | Full customization |
| 2E.6 Settings persistence | 2E.4 | 4 hrs | PlayerPrefs save/load |
| 2E.7 Audio implementation | 2C.1-3 | 12 hrs | All sounds play |
| 2E.8 Localization tables | 2E.4 | 8 hrs | Multi-language support |

---

### Phase 2F: Multiplayer Testing & Android Build (Week 5-6)
**Prerequisites:** Phase 2E complete

| Task | Dependencies | Effort | Validation |
|------|--------------|--------|------------|
| 2F.1 Multiplayer integration test (2+ clients) | 2E.1-8 | 16 hrs | 2+ clients play match |
| 2F.2 Multiplayer test (4+ clients) | 2F.1 | 16 hrs | 4 clients stable |
| 2F.3 Generate Android keystore | None | 1 hr | Keystore created |
| 2F.4 Verify Gradle/AndroidManifest | 2F.3 | 8 hrs | Config valid |
| 2F.5 Configure IL2CPP + ARM64 | 2F.3 | 16 hrs | ARM64 build succeeds |
| 2F.6 Build APK on device | 2F.5 | 24 hrs | APK installs/runs |
| 2F.7 Multiplayer device test (2+ devices) | 2F.6 | 16 hrs | Real device multiplayer |
| 2F.8 Performance profiling | 2F.7 | 12 hrs | 60 FPS, <100ms latency |
| 2F.8 Load test (50 concurrent) | 2F.7 | 8 hrs | Server stable |

---

## PARALLEL WORK STREAMS (During Asset Import)

**Can proceed while Unity imports assets (20-40 hours):**

| Stream | Tasks | Blockers |
|--------|-------|----------|
| **Stream A: C# Prefabs/Scripts** | Create all prefabs, add [SerializeField], [RequireComponent] | None (code-only) |
| **Stream B: ScriptableObject Assets** | Create WeaponDefinition, ItemDefinition, AvatarData, VehicleDefinition, BotConfig, GameModeConfig assets | None (asset creation) |
| **Stream C: Go Backend Tests** | Write Go unit/integration tests | None (Go only) |
| **Stream D: Test Infrastructure** | Create NUnit project, CI/CD pipeline | None (code-only) |
| **Stream E: Documentation** | API docs, setup guides | None (docs only) |

---

## CRITICAL PATH

```
Asset Import Complete (RM-001)
    ↓
Scene Binding (RM-002) + RequireComponent (RM-006) + SerializeField (RM-005)
    ↓
Prefab Creation (RM-003) + NavMesh Baking (RM-004) + ScriptableObjects (RM-014)
    ↓
NavMesh Complete (RM-004)
    ↓
Game Mode Implementation (RM-009) + Network Integration
    ↓
Test Infrastructure (RM-007) + Android Build (RM-008)
    ↓
Multiplayer Testing + Android Build
```

**Critical Path Duration:** ~150 hours (4-6 weeks with 2 devs)

---

## WORK STREAM ASSIGNMENTS (2 Developers)

| Developer | Primary Stream | Secondary Stream |
|-----------|----------------|------------------|
| Dev A | Scene Binding, Prefabs, NavMesh, Game Modes | Go Backend Tests |
| Dev B | ScriptableObjects, Prefabs, UI, Test Infrastructure | C# Unit Tests |

---

## VALIDATION GATES

### Gate 1: "Compiles & Connects" (End of Week 2)
- [ ] Assembly-CSharp.csproj builds in Unity
- [ ] ProtocolSerializer matches Go exactly
- [ ] GameBootstrap + GameInitializer on Launcher.unity
- [ ] Client → Server → ServerHello → Heartbeat (60s)

### Gate 2: "Playable Prototype" (End of Week 4)
- [ ] Player moves, aims, shoots in BattleRoyale
- [ ] Weapon switching, reloading, ADS work
- [ ] Vehicle enters/exits, drives
- [ ] Bot spawns, patrols, attacks
- [ ] Match starts → ends → results
- [ ] 2 clients connect, see each other, shoot

### Gate 3: "Production Candidate" (End of Week 8)
- [ ] All 18+ game modes implemented
- [ ] 80%+ unit test coverage
- [ ] 4+ concurrent clients tested
- [ ] Android APK builds, installs, runs
- [ ] Database migrations work
- [ ] Load test: 50 concurrent connections
- [ ] No memory leaks in 30-min sessions

---

## RISK MITIGATION

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| csproj regeneration overwrites manual edits | HIGH | Breaks compilation | Use Unity API / .asmdef |
| Asset import exceeds 40 hrs | MEDIUM | Delays Phase 2 | Parallel prefab work |
| Ghidra fails to recover IL2CPP | MEDIUM | Missing methods | Runtime dump fallback |
| ARMv7 binary on Play Store | HIGH | Rejection | Build ARM64 |
| No NavMesh for Bots | HIGH | Bots non-functional | Bake early |

---

*Generated: 2026-12-10 by FFNOVA Phase 2A Discovery Agent*