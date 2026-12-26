#!/usr/bin/env python3
"""Build deterministic, non-overlapping MC2IL type selector shards.

Input is MC2IL --list-types output, not filenames or guessed C# names. Each line
must be emitted by MC2IL as: TYPE_SELECTOR: <exact IL2CPP TypeAnalysisContext.FullName>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import collections
from pathlib import Path


def read_types(path: Path) -> tuple[list[str], list[dict[str, object]], int, int, int]:
    selected: list[str] = []
    diagnostics: list[dict[str, str]] = []

    for line in path.read_text(encoding="utf-8-sig").splitlines():
        selector_prefix = "TYPE_SELECTOR:"
        diagnostic_prefix = "TYPE_DIAGNOSTIC:"

        if line.startswith(selector_prefix):
            name = line[len(selector_prefix):].strip()
            if name and not name.rsplit(".", 1)[-1].startswith("<Module>"):
                selected.append(name)
            continue

        if line.startswith(diagnostic_prefix):
            payload = line[len(diagnostic_prefix):].strip()
            parts = payload.split("|", 2)
            if len(parts) == 3:
                name, assembly, token = (part.strip() for part in parts)
                diagnostics.append({
                    "full_name": name,
                    "assembly": assembly,
                    "metadata_token": token,
                })

    if not selected:
        raise SystemExit(f"No TYPE_SELECTOR entries found in {path}")

    counts = collections.Counter(selected)
    diagnostics_by_name: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for item in diagnostics:
        diagnostics_by_name[item["full_name"]].append(item)

    duplicates: list[dict[str, object]] = []
    same_assembly_duplicate_count = 0
    for name, count in sorted(counts.items(), key=lambda pair: pair[0].encode("utf-8")):
        if count <= 1:
            continue

        entries = diagnostics_by_name.get(name, [])
        assemblies = sorted({item["assembly"] for item in entries})
        tokens = sorted({item["metadata_token"] for item in entries})
        per_assembly = collections.Counter(item["assembly"] for item in entries)
        same_assembly_duplicates = sorted(
            assembly for assembly, assembly_count in per_assembly.items()
            if assembly_count > 1
        )
        if same_assembly_duplicates:
            same_assembly_duplicate_count += 1

        duplicates.append({
            "full_name": name,
            "metadata_definition_count": count,
            "diagnostic_record_count": len(entries),
            "assembly_names": assemblies,
            "metadata_tokens": tokens,
            "duplicate_within_same_assembly": bool(same_assembly_duplicates),
            "same_assembly_duplicate_names": same_assembly_duplicates,
        })

    # A whole-type selector deliberately resolves every matching context. Keep
    # each unique selector once but preserve multiplicities and metadata evidence.
    unique_names = sorted(counts, key=lambda item: item.encode("utf-8"))
    diagnostic_missing_count = max(0, len(selected) - len(diagnostics))
    return (
        unique_names,
        duplicates,
        len(selected),
        len(diagnostics),
        diagnostic_missing_count,
        same_assembly_duplicate_count,
    )

def root_type_name(name: str) -> str:
    # Nested IL2CPP types must share the same shard as their top-level owner,
    # because C# source export is emitted once per top-level type.
    return name.split("+", 1)[0]


def bucket_for(name: str, count: int) -> int:
    digest = hashlib.sha256(root_type_name(name).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--types-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--shards", type=int, default=8)
    args = parser.parse_args()

    if args.shards < 1 or args.shards > 64:
        raise SystemExit("--shards must be between 1 and 64")

    (types, duplicate_type_names, raw_type_definition_count, diagnostic_record_count,\n     diagnostic_missing_count, same_assembly_duplicate_name_count) = read_types(args.types_file)
    args.output.mkdir(parents=True, exist_ok=True)
    buckets: list[list[str]] = [[] for _ in range(args.shards)]
    for name in types:
        buckets[bucket_for(name, args.shards)].append(name)

    manifest = {
        "schema_version": 1,
        "selector_source": str(args.types_file),
        "selector_source_sha256": hashlib.sha256(args.types_file.read_bytes()).hexdigest(),
        "selection_rule": "sha256(UTF-8 top-level type name before the first +) first 8 bytes interpreted big-endian modulo shard count; nested types stay with their root",
        "shard_count": args.shards,
        "total_type_count": len(types),
        "raw_type_definition_count": raw_type_definition_count,
        "duplicate_type_name_count": len(duplicate_type_names),
        "duplicate_type_names": duplicate_type_names,
        "diagnostic_record_count": diagnostic_record_count,
        "diagnostic_missing_count": diagnostic_missing_count,
        "same_assembly_duplicate_type_name_count": same_assembly_duplicate_name_count,
        "shards": [],
    }

    for index, names in enumerate(buckets):
        names.sort(key=lambda item: item.encode("utf-8"))
        filename = f"selectors-{index:02d}.txt"
        target = args.output / filename
        body = (
            f"# Generated exact MC2IL selectors; shard {index + 1}/{args.shards}\n"
            + "".join(name + "\n" for name in names)
        )
        target.write_text(body, encoding="utf-8", newline="\n")
        manifest["shards"].append({
            "index": index,
            "file": filename,
            "type_count": len(names),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        })

    manifest_path = args.output / "shard-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({
        "total_type_count": len(types),
        "raw_type_definition_count": raw_type_definition_count,
        "duplicate_type_name_count": len(duplicate_type_names),
        "diagnostic_record_count": diagnostic_record_count,
        "diagnostic_missing_count": diagnostic_missing_count,
        "same_assembly_duplicate_type_name_count": same_assembly_duplicate_name_count,
        "shard_count": args.shards,
        "counts": [len(bucket) for bucket in buckets],
        "manifest": str(manifest_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
