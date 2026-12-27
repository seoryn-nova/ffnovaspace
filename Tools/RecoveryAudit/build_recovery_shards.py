#!/usr/bin/env python3
"""Build deterministic recovery shards from MC2IL metadata-defined type selectors."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path


def read_types(path: Path):
    selectors: list[str] = []
    diagnostics: list[dict] = []

    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.startswith("TYPE_SELECTOR:"):
            name = line[len("TYPE_SELECTOR:"):].strip()
            if name:
                selectors.append(name)
            continue

        if line.startswith("TYPE_DIAGNOSTIC_JSON:"):
            payload = line[len("TYPE_DIAGNOSTIC_JSON:"):].strip()
            try:
                record = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise SystemExit(
                    f"Invalid TYPE_DIAGNOSTIC_JSON at line {line_number}: {exc}"
                ) from exc
            if not isinstance(record, dict):
                raise SystemExit(
                    f"TYPE_DIAGNOSTIC_JSON at line {line_number} must be a JSON object."
                )
            diagnostics.append(record)

    if not selectors:
        raise SystemExit(f"No TYPE_SELECTOR entries found in {path}")

    counts = collections.Counter(selectors)
    diagnostics_by_name: dict[str, list[dict]] = collections.defaultdict(list)
    for record in diagnostics:
        full_name = record.get("FullName")
        if not isinstance(full_name, str) or not full_name:
            raise SystemExit("A type diagnostic has a missing or invalid FullName.")
        diagnostics_by_name[full_name].append(record)

    root_by_name: dict[str, str] = {}
    duplicates: list[dict] = []
    same_assembly_duplicate_count = 0

    for name, records in diagnostics_by_name.items():
        roots = sorted({
            record.get("RootFullName")
            for record in records
            if isinstance(record.get("RootFullName"), str) and record.get("RootFullName")
        })
        if len(roots) == 1:
            root_by_name[name] = roots[0]
        elif len(roots) > 1:
            # The merge gate will reject same-assembly duplicate full names.
            root_by_name[name] = roots[0]

    for name, count in sorted(counts.items(), key=lambda item: item[0].encode("utf-8")):
        if count <= 1:
            continue

        records = diagnostics_by_name.get(name, [])
        assemblies = sorted({
            str(record.get("Assembly", "")) for record in records
        })
        tokens = sorted({
            str(record.get("MetadataToken", "")) for record in records
        })
        roots = sorted({
            str(record.get("RootFullName", "")) for record in records
        })
        per_assembly = collections.Counter(
            str(record.get("Assembly", "")) for record in records
        )
        duplicates_in_same_assembly = sorted(
            assembly for assembly, assembly_count in per_assembly.items()
            if assembly_count > 1
        )
        if duplicates_in_same_assembly:
            same_assembly_duplicate_count += 1

        duplicates.append({
            "full_name": name,
            "metadata_definition_count": count,
            "diagnostic_record_count": len(records),
            "assembly_names": assemblies,
            "metadata_tokens": tokens,
            "root_full_names": roots,
            "duplicate_within_same_assembly": bool(duplicates_in_same_assembly),
            "same_assembly_duplicate_names": duplicates_in_same_assembly,
        })

    unique_names = sorted(counts, key=lambda item: item.encode("utf-8"))
    diagnostic_record_count = len(diagnostics)
    diagnostic_missing_count = max(0, len(selectors) - diagnostic_record_count)
    diagnostic_extra_count = max(0, diagnostic_record_count - len(selectors))

    return (
        unique_names,
        duplicates,
        len(selectors),
        diagnostic_record_count,
        diagnostic_missing_count,
        diagnostic_extra_count,
        same_assembly_duplicate_count,
        root_by_name,
    )


def root_type_name(name: str, root_by_name: dict[str, str]) -> str:
    """Return the metadata-declared top-level type, not a guessed string prefix."""
    return root_by_name.get(name) or name.split("+", 1)[0]


def bucket_for(name: str, shard_count: int, root_by_name: dict[str, str]) -> int:
    root = root_type_name(name, root_by_name)
    digest = hashlib.sha256(root.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % shard_count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--types-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--shards", type=int, default=16)
    args = parser.parse_args()

    if not 1 <= args.shards <= 64:
        raise SystemExit("--shards must be between 1 and 64.")

    (
        types,
        duplicate_type_names,
        raw_type_definition_count,
        diagnostic_record_count,
        diagnostic_missing_count,
        diagnostic_extra_count,
        same_assembly_duplicate_type_name_count,
        root_by_name,
    ) = read_types(args.types_file)

    args.output.mkdir(parents=True, exist_ok=True)
    buckets: list[list[str]] = [[] for _ in range(args.shards)]
    for name in types:
        buckets[bucket_for(name, args.shards, root_by_name)].append(name)

    root_mapping_json = json.dumps(
        root_by_name, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    manifest = {
        "schema_version": 2,
        "selector_source": str(args.types_file),
        "selector_source_sha256": hashlib.sha256(args.types_file.read_bytes()).hexdigest(),
        "selection_rule": (
            "sha256(UTF-8 metadata-declared root type name) first 8 bytes, "
            "big-endian modulo shard count; nested types remain with their root"
        ),
        "shard_count": args.shards,
        "total_type_count": len(types),
        "raw_type_definition_count": raw_type_definition_count,
        "duplicate_type_name_count": len(duplicate_type_names),
        "duplicate_type_names": duplicate_type_names,
        "diagnostic_record_count": diagnostic_record_count,
        "diagnostic_missing_count": diagnostic_missing_count,
        "diagnostic_extra_count": diagnostic_extra_count,
        "same_assembly_duplicate_type_name_count": same_assembly_duplicate_type_name_count,
        "root_type_mapping_count": len(root_by_name),
        "root_type_mapping_sha256": hashlib.sha256(root_mapping_json.encode("utf-8")).hexdigest(),
        "shards": [],
    }

    for index, names in enumerate(buckets):
        names.sort(key=lambda item: item.encode("utf-8"))
        filename = f"selectors-{index:02d}.txt"
        target = args.output / filename
        body = (
            f"# Exact metadata-defined MC2IL selectors; shard {index + 1}/{args.shards}\n"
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
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "total_unique_type_count": len(types),
        "raw_type_definition_count": raw_type_definition_count,
        "duplicate_type_name_count": len(duplicate_type_names),
        "diagnostic_record_count": diagnostic_record_count,
        "diagnostic_missing_count": diagnostic_missing_count,
        "diagnostic_extra_count": diagnostic_extra_count,
        "same_assembly_duplicate_type_name_count": same_assembly_duplicate_type_name_count,
        "root_type_mapping_count": len(root_by_name),
        "shard_count": args.shards,
        "counts": [len(bucket) for bucket in buckets],
        "manifest": str(manifest_path),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
