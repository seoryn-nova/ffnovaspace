#!/usr/bin/env python3
"""Audit the exact Unity Launcher startup path without launching the Editor."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

REQUIRED_STARTUP_SOURCES = (
    "Assets/Scripts/COW/GameStartup.cs",
    "Assets/Scripts/COW/COWGameEntry.cs",
    "Assets/Scripts/COW/COWGameBase.cs",
    "Assets/Scripts/COW/UILauncherController.cs",
    "Assets/Scripts/GCommon/UIBaseController.cs",
    "Assets/Scripts/GCommon/UIBaseScene.cs",
)

UNITY_DOCUMENT = re.compile(r"(?m)^--- !u!(\d+) &(-?\d+)\s*$")
SCRIPT_GUID = re.compile(r"\bm_Script:\s*\{[^}]*?\bguid:\s*([0-9a-fA-F]{32})")
GUID_LINE = re.compile(r"(?m)^guid:\s*([0-9a-fA-F]{32})\s*$")
BUILD_SCENE = re.compile(
    r"(?m)^\s*-\s*enabled:\s*([01])\s*\r?\n"
    r"\s*path:\s*(Assets/[^\r\n]*)\s*\r?\n"
    r"\s*guid:\s*([0-9a-fA-F]{32})"
)
CS_INCLUDE = re.compile(r'<Compile\s+Include="([^"]+)"')


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def normalize_repo_path(value: str) -> str:
    value = value.strip().strip('"').replace("\\", "/")
    value = re.sub(r"^[A-Za-z]:/", "", value)
    match = re.search(r"(?:^|/)(Assets/.+)$", value, re.IGNORECASE)
    if match:
        return match.group(1)
    return value.lstrip("./")


def unity_documents(text: str) -> list[tuple[str, str, str]]:
    matches = list(UNITY_DOCUMENT.finditer(text))
    result = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        result.append((match.group(1), match.group(2), text[match.end():end]))
    return result


def make_guid_index(assets: Path) -> tuple[dict[str, str], list[str], list[str]]:
    guid_to_meta: dict[str, str] = {}
    duplicate_guids: list[str] = []
    script_meta_without_source: list[str] = []

    if not assets.is_dir():
        return guid_to_meta, duplicate_guids, script_meta_without_source

    for meta_path in assets.rglob("*.meta"):
        try:
            content = read_text(meta_path)
        except OSError:
            continue
        match = GUID_LINE.search(content)
        if not match:
            continue
        guid = match.group(1).lower()
        relative = meta_path.as_posix()
        if guid in guid_to_meta and guid_to_meta[guid] != relative:
            duplicate_guids.append(
                f"{guid}: {guid_to_meta[guid]} <> {relative}"
            )
        else:
            guid_to_meta[guid] = relative

        if relative.endswith(".cs.meta"):
            source_path = Path(str(meta_path)[:-5])
            if not source_path.is_file():
                script_meta_without_source.append(source_path.as_posix())

    return guid_to_meta, duplicate_guids, script_meta_without_source


def audit_project(root: Path) -> dict[str, Any]:
    root = root.resolve()
    assets = root / "Assets"
    launcher_path = assets / "Scenes" / "Launcher.unity"
    launcher_meta = Path(str(launcher_path) + ".meta")
    build_settings_path = root / "ProjectSettings" / "EditorBuildSettings.asset"
    project_version_path = root / "ProjectSettings" / "ProjectVersion.txt"
    csproj_path = root / "Assembly-CSharp.csproj"

    blockers: list[str] = []
    warnings: list[str] = []

    actual_cs = {
        path.relative_to(root).as_posix()
        for path in assets.rglob("*.cs")
    } if assets.is_dir() else set()

    required_missing = [
        path for path in REQUIRED_STARTUP_SOURCES
        if not (root / path).is_file()
    ]
    if required_missing:
        blockers.append(
            "Required Launcher startup source files are missing: "
            + ", ".join(required_missing)
        )

    guid_to_meta, duplicate_guids, meta_without_source = make_guid_index(assets)
    if duplicate_guids:
        blockers.append(
            f"Duplicate Unity asset GUIDs detected ({len(duplicate_guids)})."
        )

    scene_component_rows = []
    unresolved_scene_scripts = []
    duplicate_enabled_scripts = []

    if not launcher_path.is_file():
        blockers.append("Assets/Scenes/Launcher.unity is missing.")
    else:
        scene_text = read_text(launcher_path)
        docs = unity_documents(scene_text)
        game_objects: dict[str, str] = {}
        components: list[dict[str, Any]] = []

        for class_id, file_id, body in docs:
            if class_id == "1":
                name_match = re.search(r"(?m)^\s*m_Name:\s*(.*?)\s*$", body)
                game_objects[file_id] = (
                    name_match.group(1).strip() if name_match else ""
                )
            elif class_id == "114":
                go_match = re.search(
                    r"(?m)^\s*m_GameObject:\s*\{fileID:\s*(-?\d+)\}", body
                )
                guid_match = SCRIPT_GUID.search(body)
                enabled_match = re.search(
                    r"(?m)^\s*m_Enabled:\s*([01])\s*$", body
                )
                components.append({
                    "file_id": file_id,
                    "game_object_id": go_match.group(1) if go_match else None,
                    "game_object_name": (
                        game_objects.get(go_match.group(1), "")
                        if go_match else ""
                    ),
                    "script_guid": guid_match.group(1).lower() if guid_match else None,
                    "enabled": enabled_match.group(1) == "1" if enabled_match else True,
                })

        # The GameObject document appears before its component documents in
        # Unity YAML, but refresh the names in case a malformed file reorders them.
        for component in components:
            component["game_object_name"] = game_objects.get(
                component["game_object_id"], component["game_object_name"]
            )

        for component in components:
            guid = component["script_guid"]
            if not guid or guid == "00000000000000000000000000000000":
                unresolved_scene_scripts.append(
                    f"fileID {component['file_id']}: no valid m_Script GUID"
                )
                continue
            if guid not in guid_to_meta:
                unresolved_scene_scripts.append(
                    f"fileID {component['file_id']}: {guid} is not present in Assets/**/*.meta"
                )
            elif guid_to_meta[guid].endswith(".cs.meta"):
                source_path = Path(str(root / guid_to_meta[guid])[:-5])
                if not source_path.is_file():
                    unresolved_scene_scripts.append(
                        f"fileID {component['file_id']}: script source missing for {guid}"
                    )

        if unresolved_scene_scripts:
            blockers.append(
                f"Launcher has unresolved MonoBehaviour script references "
                f"({len(unresolved_scene_scripts)})."
            )

        startup_components = [
            c for c in components
            if c["game_object_name"] == "GameStartup"
        ]
        enabled_by_guid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for component in startup_components:
            if component["enabled"]:
                enabled_by_guid[component["script_guid"]].append(component)

        for guid, active in enabled_by_guid.items():
            if len(active) > 1:
                duplicate_enabled_scripts.append({
                    "game_object": "GameStartup",
                    "script_guid": guid,
                    "enabled_component_file_ids": [x["file_id"] for x in active],
                })

        game_startup_guid = None
        startup_meta_path = root / "Assets/Scripts/COW/GameStartup.cs.meta"
        if startup_meta_path.is_file():
            match = GUID_LINE.search(read_text(startup_meta_path))
            if match:
                game_startup_guid = match.group(1).lower()

        active_startup = [
            c for c in startup_components
            if c["enabled"] and c["script_guid"] == game_startup_guid
        ]
        if len(active_startup) != 1:
            blockers.append(
                "Launcher must contain exactly one enabled COW.GameStartup "
                f"component; found {len(active_startup)}."
            )
        if duplicate_enabled_scripts:
            blockers.append(
                "Launcher has duplicate enabled scripts on a single GameObject."
            )

        scene_component_rows = components

        if not launcher_meta.is_file():
            blockers.append("Launcher.unity.meta is missing.")
        elif build_settings_path.is_file():
            scene_guid_match = GUID_LINE.search(read_text(launcher_meta))
            build_match = next(
                (
                    match for match in BUILD_SCENE.finditer(read_text(build_settings_path))
                    if match.group(2).strip().replace("\\", "/") == "Assets/Scenes/Launcher.unity"
                ),
                None,
            )
            if not scene_guid_match:
                blockers.append("Launcher.unity.meta has no GUID.")
            elif not build_match:
                blockers.append("Launcher.unity is not registered in EditorBuildSettings.")
            elif build_match.group(3).lower() != scene_guid_match.group(1).lower():
                blockers.append("Launcher build-settings GUID does not match Launcher.unity.meta.")

    if not build_settings_path.is_file():
        blockers.append("ProjectSettings/EditorBuildSettings.asset is missing.")

    build_scenes = []
    missing_build_scenes = []
    if build_settings_path.is_file():
        settings = read_text(build_settings_path)
        for match in BUILD_SCENE.finditer(settings):
            enabled = match.group(1) == "1"
            scene_rel = match.group(2).strip().replace("\\", "/")
            scene_guid = match.group(3).lower()
            exists = (root / scene_rel).is_file()
            if not exists:
                missing_build_scenes.append(scene_rel)
            build_scenes.append({
                "path": scene_rel,
                "enabled": enabled,
                "guid": scene_guid,
                "exists": exists,
            })
        if missing_build_scenes:
            warnings.append(
                f"{len(missing_build_scenes)} EditorBuildSettings scene paths "
                "are missing; this does not stop opening Launcher, but will "
                "break builds that include them."
            )

    source_include_count = 0
    missing_project_sources: list[str] = []
    if csproj_path.is_file():
        for include in CS_INCLUDE.findall(read_text(csproj_path)):
            normalized = normalize_repo_path(include)
            if not normalized.startswith("Assets/") or not normalized.lower().endswith(".cs"):
                continue
            source_include_count += 1
            if normalized not in actual_cs:
                missing_project_sources.append(normalized)
        if missing_project_sources:
            warnings.append(
                f"Assembly-CSharp.csproj lists {source_include_count} Assets C# "
                f"sources but {len(missing_project_sources)} do not exist in this checkout. "
                "Unity regenerates IDE project files, but the previous Unity log "
                "contains CS2001 for these missing sources."
            )

    version_text = (
        read_text(project_version_path).strip()
        if project_version_path.is_file() else "<missing>"
    )

    report = {
        "status": "BLOCKED" if blockers else "STATIC_PREFLIGHT_PASS",
        "project_root": str(root),
        "unity_version": version_text,
        "actual_asset_csharp_files": len(actual_cs),
        "required_startup_sources": list(REQUIRED_STARTUP_SOURCES),
        "missing_required_startup_sources": required_missing,
        "launcher_scene": {
            "exists": launcher_path.is_file(),
            "component_count": len(scene_component_rows),
            "game_startup_components": [
                row for row in scene_component_rows
                if row["game_object_name"] == "GameStartup"
            ],
            "unresolved_script_references": unresolved_scene_scripts,
            "duplicate_enabled_scripts": duplicate_enabled_scripts,
        },
        "build_scenes": {
            "count": len(build_scenes),
            "enabled_count": sum(1 for row in build_scenes if row["enabled"]),
            "missing_count": len(missing_build_scenes),
            "missing_paths_sample": missing_build_scenes[:100],
        },
        "project_compile_list": {
            "source_include_count": source_include_count,
            "missing_source_count": len(missing_project_sources),
            "missing_source_sample": missing_project_sources[:100],
        },
        "duplicate_asset_guids": duplicate_guids[:100],
        "script_meta_without_source_count": len(meta_without_source),
        "script_meta_without_source": meta_without_source[:100],
        "blockers": blockers,
        "warnings": warnings,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()

    report = audit_project(args.project_root)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")

    return 0 if args.report_only or report["status"] != "BLOCKED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
