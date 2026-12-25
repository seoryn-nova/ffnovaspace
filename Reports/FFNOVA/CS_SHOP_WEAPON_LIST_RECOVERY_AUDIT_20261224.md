# Clash Squad Shop Weapon List Recovery Audit — 2026-12-24

Workflow:
- [FFNOVA Clash Squad Essential Methods — run 51533415726](https://github.com/seoryn-nova/ffnovaspace/actions/runs/51533415726)
- Job: `cs_shop_weapon_list`
- Artifact: `ffnova-cs_shop_weapon_list-1-62-2`
- Artifact ID: `17746837587`
- MC2IL revision: `e3a836b6664c80fd050de7f7470db410acdc523b`

## Execution

- Process exit code: 0.
- Generated CIL bodies: 1 / 1.
- Empty/unavailable: 0.
- Analysis/codegen failures: 0.
- Output file: `COW/RoomCreateRuleDataManager.cs`.

## Selector
`COW.RoomCreateRuleDataManager::GetCSShopWeaponList`

## Partial structural evidence

The emitted body performs reads at these offsets from the manager object:
- `this + 48`: `m_CreateRoomCSShopWeaponDic`
- `this + 52`: `m_CreateRoomCSShopWeaponList`
- `this + 56`: `m_CreateRoomCSShopItemList`

The emitted class field order also associates:
- `m_CreateRoomCSShopWeaponDic` with `Dictionary<..., List<RoomCreateCSShopData>>`
- `m_CreateRoomCSShopWeaponList` with `List<RoomCreateCSShopData>`
- `m_CreateRoomCSShopItemList` with `List<RoomCreateCSShopData>`
- `m_CSShopTypeTabList` with a list whose element type is not correctly resolved.

These offsets are useful evidence for a future layout map, but should be checked against the serialized class/metadata before use.

## Quality gate — FAIL

- The method parameter is emitted as `TypedReference`.
- The dictionary key type is emitted as `TypedReference`.
- Dictionary lookup uses a `0f` placeholder.
- The method contains an uninitialized/null dictionary branch and a raw null-pointer placeholder.
- The item/list comparison path has `Expected Obj, but got I4/F4` diagnostics.
- The class static fields and the `MapConfigInfo` layout are degraded (large implausible struct size and TypedReference arrays).

The output does not safely establish the shop category enum, the dictionary key semantics, or the exact fallback behavior. Do not merge it into Unity or construct shop data from the guessed key.

## Next focused targets

Recover together with type/field context:
- `RoomCreateRuleDataManager::LoadRoomCreateCSShop`
- `RoomCreateRuleDataManager::GetCSShopTypeTabList`
- `RoomCreateRuleDataManager::GetCSEcoList`
- any small helper called by the loader

Then compare the actual dictionary construction and serialized `RoomCreate_CSShop` / `RoomCreate_CSEco` records. Only after the enum/key type is resolved should this getter be rewritten or integrated.
