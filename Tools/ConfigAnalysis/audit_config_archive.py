#!/usr/bin/env python3
"""Read-only structural audit for FFNOVA's bundled config.zip.

This tool does not decrypt, rewrite, or extract game data. It validates the
8-byte file envelope, inventories table names, and fingerprints encrypted-looking
payload blocks so the correct runtime decoder can be located and tested.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import struct
import zipfile
from pathlib import Path

TARGETS = (
    "ActiveSkill.bytes", "AvatarSkill.bytes", "AvatarSkillSlot.bytes",
    "BuffData.bytes", "BuffBehaviorData.bytes", "BuffPreconditionData.bytes",
    "WeaponTable.bytes", "AttachmentTable.bytes", "GrenadeTable.bytes",
    "GameVar.bytes", "DoubleJumpTable.bytes", "CSRank.bytes",
    "CSRankingAward.bytes", "RoomCreate_CSEco.bytes", "RoomCreate_CSShop.bytes",
    "Pet.bytes", "PetSkillInfo.bytes", "PetSkillLevel.bytes",
    "WeaponTablePVE.bytes", "MapConfig.bytes",
)

def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = collections.Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()

    archive = Path(args.archive)
    output = Path(args.output)
    summary_path = Path(args.summary)
    if not archive.is_file():
        raise SystemExit(f"Archive not found: {archive}")

    result: dict = {
        "archive": str(archive),
        "archive_size_bytes": archive.stat().st_size,
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    }
    prefix_groups: collections.Counter[str] = collections.Counter()
    byte_rows: list[dict] = []
    corrupt: list[str] = []
    json_rows: list[dict] = []
    directory_counts: collections.Counter[str] = collections.Counter()

    with zipfile.ZipFile(archive, "r") as zf:
        bad_member = zf.testzip()
        if bad_member:
            raise SystemExit(f"ZIP CRC failure: {bad_member}")
        infos = zf.infolist()
        files = [i for i in infos if not i.is_dir()]
        result["zip_entries_including_directories"] = len(infos)
        result["file_count"] = len(files)
        result["directory_entry_count"] = len(infos) - len(files)
        result["uncompressed_total_bytes"] = sum(i.file_size for i in files)
        result["file_extension_counts"] = dict(collections.Counter(
            (Path(i.filename).suffix.lower() or "[none]") for i in files
        ))

        for info in files:
            parent = str(Path(info.filename).parent)
            directory_counts[parent] += 1
            suffix = Path(info.filename).suffix.lower()
            if suffix == ".bytes":
                raw = zf.read(info)
                row = {
                    "path": info.filename,
                    "zip_uncompressed_size": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "raw_prefix_32": raw[:32].hex(),
                }
                if len(raw) >= 8:
                    declared, padded = struct.unpack_from("<II", raw, 0)
                    payload = raw[8:]
                    valid = (
                        padded % 8 == 0
                        and declared <= padded
                        and len(raw) == 8 + padded
                    )
                    row.update({
                        "declared_payload_length": declared,
                        "padded_payload_length": padded,
                        "envelope_valid": valid,
                        "padding_bytes": padded - declared if declared <= padded else None,
                        "padding_all_zero": (not any(payload[declared:])) if declared <= padded else None,
                        "payload_prefix_8": payload[:8].hex(),
                        "payload_prefix_16": payload[:16].hex(),
                        "payload_entropy_bits_per_byte": round(entropy(payload), 4),
                    })
                    if valid:
                        prefix_groups[payload[:8].hex()] += 1
                    else:
                        corrupt.append(info.filename)
                else:
                    row["envelope_valid"] = False
                    corrupt.append(info.filename)
                byte_rows.append(row)
            elif suffix == ".json":
                raw = zf.read(info)
                item = {"path": info.filename, "size": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()}
                try:
                    parsed = json.loads(raw.decode("utf-8-sig"))
                    item["valid_json"] = True
                    item["top_level_type"] = type(parsed).__name__
                    if isinstance(parsed, dict):
                        item["top_level_keys"] = list(parsed.keys())[:30]
                except (UnicodeDecodeError, json.JSONDecodeError):
                    item["valid_json"] = False
                json_rows.append(item)

    result["bytes_file_count"] = len(byte_rows)
    result["bytes_envelope_valid_count"] = sum(1 for x in byte_rows if x.get("envelope_valid"))
    result["bytes_envelope_invalid_count"] = len(corrupt)
    result["bytes_files"] = sorted(byte_rows, key=lambda x: x["path"].lower())
    result["json_files"] = sorted(json_rows, key=lambda x: x["path"].lower())
    result["directory_file_counts"] = [
        {"path": k, "files": v} for k, v in directory_counts.most_common()
    ]
    result["payload_prefix_families"] = [
        {"prefix_hex": k, "file_count": v} for k, v in prefix_groups.most_common()
    ]
    by_basename = {Path(x["path"]).name: x for x in byte_rows}
    result["priority_table_samples"] = [
        by_basename[name] for name in TARGETS if name in by_basename
    ]
    result["priority_tables_not_found"] = [
        name for name in TARGETS if name not in by_basename
    ]
    result["corrupt_or_unrecognized_envelopes"] = corrupt

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")

    md = [
        "# FFNOVA config.zip structural audit",
        "",
        f"- Archive size: {result['archive_size_bytes']:,} bytes",
        f"- Archive SHA-256: `{result['archive_sha256']}`",
        f"- ZIP entries: {result['zip_entries_including_directories']:,}",
        f"- Files: {result['file_count']:,}",
        f"- Uncompressed bytes: {result['uncompressed_total_bytes']:,}",
        f"- .bytes tables: {result['bytes_file_count']:,}",
        f"- Valid 8-byte envelopes: {result['bytes_envelope_valid_count']:,}",
        f"- Invalid/unrecognized envelopes: {result['bytes_envelope_invalid_count']:,}",
        "",
        "## Most common payload prefixes (first 8 bytes after envelope)",
        "",
        "| Prefix | Files |",
        "|---|---:|",
    ]
    for group in result["payload_prefix_families"][:40]:
        md.append(f"| `{group['prefix_hex']}` | {group['file_count']} |")
    md += ["", "## Priority table samples", "",
           "| Table | Raw bytes | Declared | Padded | Prefix | Entropy |",
           "|---|---:|---:|---:|---|---:|"]
    for row in result["priority_table_samples"]:
        md.append(
            f"| `{row['path']}` | {row['zip_uncompressed_size']} | "
            f"{row.get('declared_payload_length', '')} | {row.get('padded_payload_length', '')} | "
            f"`{row.get('payload_prefix_8', '')}` | {row.get('payload_entropy_bits_per_byte', '')} |"
    md += ["", "## Unrecognized .bytes envelopes", ""]
    invalid_rows = [x for x in byte_rows if not x.get("envelope_valid")]
    if invalid_rows:
        for row in invalid_rows:
            md.append(f"- `{row['path']}`: raw size {row['zip_uncompressed_size']} bytes; prefix `{row.get('raw_prefix_32', '')}`")
    else:
        md.append("None.")
        )
    md += ["", "## Notes", "",
           "This is a read-only container/envelope audit. It does not decrypt table payloads or infer their schema.",
           "The payload prefixes are fingerprints for grouping files; they are not asserted to be encryption keys.",
           ""]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    if corrupt:
        print(f"\nNOTE: {len(corrupt)} .bytes files use a non-standard or unrecognized envelope; see the report. This is diagnostic output, not an audit crash.")
    print(f"\nJSON report: {output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())