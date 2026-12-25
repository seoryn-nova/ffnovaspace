# Plain-Text Config Data Audit — Free Fire 1.62.2 archive candidate

Date: 2026-12-24
Source ZIP: `Assets/Resources/config.zip`
Archive SHA-256: `45f8655d2e2147a0a6424eac0e51ecd8fbbc729adbb8728628e8e8664957a5f0`
Extraction: [config payload artifact from run 51529309125](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51529309125)

## Scope

The config archive contains 20 source JSON files that parse successfully, in addition to the generated extraction manifest. These are not encrypted `.bytes` tables. They are immediately readable data and should be retained separately from the encrypted table pipeline.

## Readable JSON families

| File family | Observed structure / count |
|---|---|
| `GraphicQualityConfig.json` | Quality tiers: Lowest, Low, Ultra; each has Low/Medium/High subtiers and graphics flags |
| `InGameHudConfig.json` | 48 HUD entries with anchors, coordinates, scaling, alpha and lock settings |
| `InGameHudNewConfig.json` | Parallel HUD preset structure |
| `VehicleConfig.json` | 10 vehicle IDs |
| Per-map `VehicleConfig.json` | 6–9 vehicle IDs in each map/mode variant |
| `TrainingMiniGame.json` | Shooting, ice-wall practice, billboard and server mini-game settings |
| `ResconfOptionalAb_*.json` | Optional AssetBundle lists for Map1 and Werewolves |
| `ResconfMovie.json` | Movie loading toggle |
| `PVP_Sonoran_ADS.json` | 203 scene objects; 7 GameZoneInfo2 entries; 2 ADS1V1Points |

Map/mode vehicle configuration files are present for:
- Azores, Azores Fate, Azores Speed, Azores Zombie.
- Paradise, Paradise Fate, Paradise Speed, Paradise Tutorial, Paradise Zombie, Paradise Zombieground.
- Sonoran.

## Scene object data

`PVP_Sonoran_ADS.json` includes placement records containing object names, position, rotation, scale and embedded `userData` JSON. A sample object is `TimingItemGenerator1020`, with `ItemID=2006` and `RefreshInterval=30.0`. The document includes 203 object entries and separate mode-specific arrays.

This data is useful for validating map object placement and runtime spawners, but it belongs to the Sonoran ADS scene and must not be conflated with the base Clash Squad map configuration.

## Integration status

- These JSONs are readable and parseable.
- They have not yet been bound to recovered runtime loaders.
- No Unity scene/prefab changes were made.
- The 693 `.bytes` files remain a separate encryption/decryption task.
- Do not infer weapon or skill values from these JSON files; their visible contents are HUD, quality, vehicle, training, optional bundle and scene-placement configurations.

## Priority

Retain this plain-text data as a verified reference set. The immediate critical path remains:
1. recover `ResDecryption` and `ConfigDataManager` to read encrypted tables;
2. recover the Clash Squad room/shop methods and combat/damage calculations;
3. bind only after method semantics and schema IDs are verified.
