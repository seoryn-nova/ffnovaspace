#!/usr/bin/env python3
"""Validate Unity 2018 project paths, script GUIDs, Launcher MonoBehaviours and build scenes."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

GUID = re.compile(r"(?m)^guid:\s*([0-9a-fA-F]{32})\s*$")
SCRIPT_REF = re.compile(r"m_Script:\s*\{[^}]*?guid:\s*([0-9a-fA-F]{32})", re.S)
GAMEOBJECT_DOC = re.compile(r"(?ms)^--- !u!1 &(\d+)\s*\n(.*?)(?=^--- !u!|\Z)")
MONO_DOC = re.compile(r"(?ms)^--- !u!114 &(\d+)\s*\n(.*?)(?=^--- !u!|\Z)")
NAME = re.compile(r"(?m)^\s*m_Name:\s*(.*?)\s*$")
GAMEOBJECT_ID = re.compile(r"(?m)^\s*m_GameObject:\s*\{fileID:\s*(\d+)\s*\}")
GUID_IN_MONO = re.compile(r"(?m)^\s*m_Script:\s*\{[^}]*?guid:\s*([0-9a-fA-F]{32})")
ENABLED = re.compile(r"^\s*-\s*enabled:\s*([01])\s*$")

REQUIRED = {
    "UIRoot": "UIRoot",
    "Camera": "UICamera",
    "SDKManager": "SDKManager",
    "GameStartup": "GameStartup",
    "GarenaMSDK": "GarenaMSDKMgr",
    "AppsFlyerObject": "AppsFlyerObject",
    "Hint01": "UISprite",
    "Hint02": "UISprite",
    "GlobalUIEditorHelper": "GlobalUIEditorHelper",
    "ClickEffectPanel": "FrontEndClickEffect",
    "NetworkInitializer": "NetworkInitializer",
}

def script_meta_matches_type(script_path: str, type_name: str) -> bool:
    """Match <Type>.cs.meta paths independent of the host OS path separator."""
    basename = script_path.replace("\\", "/").rsplit("/", 1)[-1]
    return basename.casefold() == (type_name + ".cs.meta").casefold()


def fail(report: dict, message: str) -> None:
    report["errors"].append(message)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.project_root.resolve()
    report = {
        "project_root": str(root),
        "unity_version": None,
        "script_sources": 0,
        "script_meta_files": 0,
        "unique_script_guids": 0,
        "launcher_mono_behaviours": 0,
        "launcher_unique_script_guids": 0,
        "build_scenes": 0,
        "enabled_build_scenes": 0,
        "errors": [],
        "warnings": [],
        "launcher_components": [],
        "build_scene_results": [],
        "result": "FAIL",
    }

    version_path = root / "ProjectSettings" / "ProjectVersion.txt"
    if not version_path.is_file():
        fail(report, "Missing ProjectSettings/ProjectVersion.txt")
    else:
        m = re.search(r"(?m)^m_EditorVersion:\s*(\S+)", version_path.read_text(encoding="utf-8", errors="replace"))
        report["unity_version"] = m.group(1) if m else None
        if report["unity_version"] != "2018.4.11f1":
            fail(report, "Expected Unity 2018.4.11f1; found " + str(report["unity_version"]))

    scripts_root = root / "Assets" / "Scripts"
    if not scripts_root.is_dir():
        fail(report, "Missing Assets/Scripts")
        script_sources = []
    else:
        script_sources = sorted(scripts_root.rglob("*.cs"))
    report["script_sources"] = len(script_sources)

    meta_files = sorted(scripts_root.rglob("*.cs.meta")) if scripts_root.is_dir() else []
    report["script_meta_files"] = len(meta_files)
    guid_to_path = {}
    duplicate_guids = []
    for meta in meta_files:
        matches = GUID.findall(meta.read_text(encoding="utf-8", errors="replace"))
        if len(matches) != 1:
            fail(report, f"{meta.relative_to(root)} must contain exactly one GUID; found {len(matches)}")
            continue
        guid = matches[0].lower()
        if guid in guid_to_path:
            duplicate_guids.append((guid, guid_to_path[guid], str(meta.relative_to(root))))
        else:
            guid_to_path[guid] = str(meta.relative_to(root))
        source = Path(str(meta)[:-5])
        if not source.is_file():
            fail(report, f"Script metadata has no source file: {meta.relative_to(root)}")
    report["unique_script_guids"] = len(guid_to_path)
    for guid, first, second in duplicate_guids:
        fail(report, f"Duplicate script GUID {guid}: {first} and {second}")

    for source in script_sources:
        meta = Path(str(source) + ".meta")
        if not meta.is_file():
            fail(report, f"Script source has no .meta file: {source.relative_to(root)}")

    launcher_path = root / "Assets" / "Scenes" / "Launcher.unity"
    if not launcher_path.is_file():
        fail(report, "Missing Assets/Scenes/Launcher.unity")
        launcher_text = ""
    else:
        launcher_text = launcher_path.read_text(encoding="utf-8", errors="replace")

    gameobjects = {}
    for match in GAMEOBJECT_DOC.finditer(launcher_text):
        object_id, body = match.group(1), match.group(2)
        name_match = NAME.search(body)
        if name_match:
            gameobjects[object_id] = name_match.group(1).strip()

    component_rows = []
    launcher_guids = set()
    for match in MONO_DOC.finditer(launcher_text):
        component_id, body = match.group(1), match.group(2)
        go = GAMEOBJECT_ID.search(body)
        script = GUID_IN_MONO.search(body)
        if not go or not script:
            continue
        go_id = go.group(1)
        guid = script.group(1).lower()
        launcher_guids.add(guid)
        component_rows.append({
            "component_file_id": component_id,
            "game_object": gameobjects.get(go_id, "<unknown>"),
            "game_object_file_id": go_id,
            "script_guid": guid,
            "script_path": guid_to_path.get(guid),
        })
        if guid not in guid_to_path:
            fail(report, f"Launcher component {component_id} on {gameobjects.get(go_id, go_id)} has unresolved script GUID {guid}")
    report["launcher_mono_behaviours"] = len(component_rows)
    report["launcher_unique_script_guids"] = len(launcher_guids)
    report["launcher_components"] = component_rows

    for object_name, type_name in REQUIRED.items():
        matching = [row for row in component_rows if row["game_object"] == object_name]
        if not matching:
            fail(report, f"Launcher required GameObject has no MonoBehaviour: {object_name}")
            continue
        script_paths = [row["script_path"] for row in matching if row["script_path"]]
        # Unity MonoScript metadata is stored as <source>.cs.meta. Compare
        # the normalized basename directly: Path semantics can differ when
        # auditing repositories produced on Windows vs Linux.
        type_candidates = [
            path for path in script_paths
            if script_meta_matches_type(path, type_name)
        ]
        if not type_candidates:
            fail(report, f"Launcher {object_name} has no resolved {type_name}.cs component; resolved={script_paths}")

    settings_path = root / "ProjectSettings" / "EditorBuildSettings.asset"
    if not settings_path.is_file():
        fail(report, "Missing ProjectSettings/EditorBuildSettings.asset")
    else:
        lines = settings_path.read_text(encoding="utf-8", errors="replace").splitlines()
        entries = []
        current = None
        for line in lines:
            enabled_match = ENABLED.match(line)
            if enabled_match:
                if current is not None:
                    entries.append(current)
                current = {"enabled": enabled_match.group(1) == "1", "path": "", "guid": ""}
                continue
            if current is None:
                continue
            path_match = re.match(r"^\s*path:\s*(.*?)\s*$", line)
            if path_match:
                current["path"] = path_match.group(1).strip()
                continue
            guid_match = re.match(r"^\s*guid:\s*([0-9a-fA-F]{32})\s*$", line)
            if guid_match:
                current["guid"] = guid_match.group(1).lower()
        if current is not None:
            entries.append(current)

        entries = [e for e in entries if e["path"]]
        report["build_scenes"] = len(entries)
        report["enabled_build_scenes"] = sum(1 for e in entries if e["enabled"])
        launcher_enabled = False
        for entry in entries:
            path = entry["path"]
            scene = root / path
            result = {"path": path, "enabled": entry["enabled"], "guid": entry["guid"], "exists": scene.is_file()}
            if not scene.is_file():
                fail(report, "Build Settings scene file missing: " + path)
            else:
                scene_meta = Path(str(scene) + ".meta")
                meta_guid = None
                if scene_meta.is_file():
                    meta_match = GUID.search(scene_meta.read_text(encoding="utf-8", errors="replace"))
                    meta_guid = meta_match.group(1).lower() if meta_match else None
                if not scene_meta.is_file():
                    fail(report, "Build Settings scene has no .meta file: " + path)
                elif entry["guid"] and meta_guid != entry["guid"]:
                    fail(report, f"Build Settings scene GUID mismatch for {path}: setting={entry['guid']} meta={meta_guid}")
                result["meta_guid"] = meta_guid
            report["build_scene_results"].append(result)
            if path.replace("\\", "/") == "Assets/Scenes/Launcher.unity" and entry["enabled"]:
                launcher_enabled = True
        if not launcher_enabled:
            fail(report, "Launcher.unity is not enabled in EditorBuildSettings.asset")

    if report["script_sources"] != report["script_meta_files"]:
        report["warnings"].append("C# source and .meta file counts differ; review before Unity import.")
    report["result"] = "PASS" if not report["errors"] else "FAIL"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
