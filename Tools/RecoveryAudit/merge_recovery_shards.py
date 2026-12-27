#!/usr/bin/env python3
"""Merge disjoint per-type MC2IL C# recovery artifacts and method audits."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import shutil
from pathlib import Path


def read_selectors(path: Path) -> list[str]:
    names = [
        line.strip()
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return names


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shards-root", type=Path, required=True)
    parser.add_argument("--selectors-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    manifest_path = args.selectors_root / "selector-shards" / "shard-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_shards = int(manifest["shard_count"])
    all_selectors: set[str] = set()

    output_sources = args.output / "Source" / "Assembly-CSharp"
    output_sources.mkdir(parents=True, exist_ok=True)
    output_references = args.output / "References"
    output_references.mkdir(parents=True, exist_ok=True)

    merged_records: list[dict] = []
    merged_type_coverage: list[dict] = []
    merged_statuses: collections.Counter[str] = collections.Counter()
    shard_results: list[dict] = []
    copied_sources = 0
    source_bytes = 0
    copied_references = 0
    reference_bytes = 0
    reference_collisions: list[str] = []
    collisions: list[str] = []

    for shard in manifest["shards"]:
        index = int(shard["index"])
        selector_file = args.shards_root / f"ffnova-1-62-2-assembly-csharp-shard-{index}" / "selector-input" / "selector-shards" / shard["file"]
        shard_root = args.shards_root / f"ffnova-1-62-2-assembly-csharp-shard-{index}"
        recovery_root = shard_root / "recovery-out"
        source_root = recovery_root / "CSharp" / "Assembly-CSharp"
        audit_path = recovery_root / "recovery-audit.json"
        process_path = recovery_root / "process-exit-code.txt"
        summary_path = recovery_root / "shard-summary.json"
        quality_path = recovery_root / "csharp-quality-report.json"

        row: dict = {
            "shard": index,
            "selector_file_present": selector_file.is_file(),
            "artifact_present": shard_root.is_dir(),
            "process_exit_code": None,
            "audit_present": audit_path.is_file(),
            "summary_present": summary_path.is_file(),
            "quality_present": quality_path.is_file(),
            "source_file_count": 0,
            "source_bytes": 0,
            "selected_method_records": 0,
            "selected_type_coverage_records": 0,
            "status_counts": {},
        }

        if selector_file.is_file():
            names = read_selectors(selector_file)
        else:
            names = []
        all_selectors.update(names)

        if process_path.is_file():
            try:
                row["process_exit_code"] = int(process_path.read_text().strip())
            except ValueError:
                row["process_exit_code"] = -1

        if source_root.is_dir():
            for source in sorted(source_root.rglob("*.cs")):
                relative = source.relative_to(source_root)
                target = output_sources / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    if hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
                        collisions.append(str(relative))
                        continue
                else:
                    shutil.copy2(source, target)
                    copied_sources += 1
                    source_bytes += source.stat().st_size
                row["source_file_count"] += 1
                row["source_bytes"] += source.stat().st_size

        # Preserve a consistent set of non-target assemblies for the C# 7.3
        # compile check. Assembly-CSharp is rebuilt from merged source instead.
        for reference in sorted(recovery_root.glob("*.dll")):
            if reference.name.lower() == "assembly-csharp.dll":
                continue
            target_reference = output_references / reference.name
            if target_reference.exists():
                # Keep the first shard's reference copy. Output MVID/build metadata
                # may differ between shard builds even when the declared API is stable.
                continue
            shutil.copy2(reference, target_reference)
            copied_references += 1
            reference_bytes += reference.stat().st_size

        if audit_path.is_file() and names:
            audit = json.loads(audit_path.read_text(encoding="utf-8"))
            selected_set = set(names)
            records = [
                item for item in audit.get("Methods", [])
                if item.get("Assembly") == "Assembly-CSharp"
                and item.get("Type") in selected_set
            ]
            merged_records.extend(records)
            counts = collections.Counter(item.get("Status", "UNKNOWN") for item in records)
            merged_statuses.update(counts)
            row["selected_method_records"] = len(records)
            row["status_counts"] = dict(sorted(counts.items()))

            coverage_records = [
                item for item in audit.get("TypeCoverage", [])
                if item.get("Assembly") == "Assembly-CSharp"
                and item.get("Type") in selected_set
            ]
            merged_type_coverage.extend(coverage_records)
            row["selected_type_coverage_records"] = len(coverage_records)

        if summary_path.is_file():
            try:
                row["shard_summary"] = json.loads(summary_path.read_text(encoding="utf-8"))
                row["recursive_type_name_warning_count"] = int(
                    row["shard_summary"].get("recursive_type_name_warning_count", 0)
                )
                row["recursive_type_name_warning_keys"] = row["shard_summary"].get(
                    "recursive_type_name_warning_keys", []
                )
                row["function_pointer_warning_count"] = int(
                    row["shard_summary"].get("function_pointer_warning_count", 0)
                )
                row["missing_primitive_type_warning_count"] = int(
                    row["shard_summary"].get("missing_primitive_type_warning_count", 0)
                )
            except (json.JSONDecodeError, TypeError, ValueError):
                row["shard_summary"] = {"error": "invalid JSON or invalid resolution diagnostics"}
                row["recursive_type_name_warning_count"] = -1

        if quality_path.is_file():
            try:
                q = json.loads(quality_path.read_text(encoding="utf-8"))
                row["csharp_quality"] = q.get("quality", "UNKNOWN")
                row["csharp_blockers"] = q.get("blocking_reasons", [])
            except json.JSONDecodeError:
                row["csharp_quality"] = "INVALID_JSON"

        shard_results.append(row)

    coverage_by_type: dict[str, list[dict]] = collections.defaultdict(list)
    for coverage in merged_type_coverage:
        coverage_by_type[str(coverage.get("Type", ""))].append(coverage)

    duplicate_coverage_types = sorted(
        type_name for type_name, records in coverage_by_type.items() if len(records) != 1
    )
    missing_coverage_types = sorted(set(all_selectors) - set(coverage_by_type))
    selected_expected_methods = sum(
        int(records[0].get("ExpectedMetadataMethodCount", 0))
        for records in coverage_by_type.values() if records
    )
    selected_audited_methods = sum(
        int(records[0].get("AuditedMetadataMethodCount", 0))
        for records in coverage_by_type.values() if records
    )
    selected_missing_methods = sum(
        int(records[0].get("MissingMetadataMethodCount", 0))
        for records in coverage_by_type.values() if records
    )
    selected_unexpected_methods = sum(
        int(records[0].get("UnexpectedMetadataMethodCount", 0))
        for records in coverage_by_type.values() if records
    )
    root_mapping = manifest.get("root_type_mapping", {})
    expected_root_source_count = len(set(root_mapping.values())) if isinstance(root_mapping, dict) else 0

    recursive_type_name_warning_shards = [
        row["shard"] for row in shard_results
        if row.get("recursive_type_name_warning_count", 0) != 0
    ]
    recursive_type_name_warning_count = sum(
        max(0, int(row.get("recursive_type_name_warning_count", 0)))
        for row in shard_results
    )
    function_pointer_warning_count = sum(
        max(0, int(row.get("function_pointer_warning_count", 0)))
        for row in shard_results
    )
    missing_primitive_type_warning_count = sum(
        max(0, int(row.get("missing_primitive_type_warning_count", 0)))
        for row in shard_results
    )

    duplicates = len(all_selectors) != sum(int(s["type_count"]) for s in manifest["shards"])
    failed_shards = [
        row["shard"] for row in shard_results
        if row["process_exit_code"] != 0 or not row["audit_present"]
        or not row["selector_file_present"]
    ]

    fatal_statuses = {
        "AnalysisOrCodegenFailed",
        "GeneratedWithNotImplemented",
        "GeneratedWithWarnings",
        "ZeroRawBytes",
        "NoDecodedIsil",
        "SkippedByMethodSizeLimit",
        "GenericVariantsWithoutNativePointer",
        "UnexpectedEmptyIsilState",
    }
    semantic_failures = [
        item for item in merged_records
        if item.get("Status") in fatal_statuses or item.get("CilStackAuditFailed") is True
        or (
            item.get("Status") == "NoNativePointer"
            and not item.get("IsAbstractMetadataMethod")
            and not item.get("IsInternalCallMetadataMethod")
            and not (
                item.get("IsGenericMethodDefinition")
                and int(item.get("GenericVariantCount", 0)) == 0
            )
        )
    ]

    audit_document = {
        "SchemaVersion": "FFNOVA-MERGED-SHARD-AUDIT-1",
        "Target": {
            "Game": "Free Fire 1.62.2",
            "UnityVersion": "2018.4.11f1",
            "Assembly": "Assembly-CSharp",
        },
        "SelectorManifest": manifest,
        "MergedSelectedMethodCount": len(merged_records),
        "SelectedMethodStatusCounts": dict(sorted(merged_statuses.items())),
        "SelectedTypeCoverageCount": len(merged_type_coverage),
        "SelectedTypeCoverage": sorted(
            merged_type_coverage,
            key=lambda item: (item.get("Assembly", ""), item.get("Type", "")),
        ),
        "Methods": sorted(
            merged_records,
            key=lambda item: (
                item.get("Type", ""),
                item.get("Method", ""),
                item.get("MetadataToken", 0),
            ),
        ),
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "recovery-audit-selected-methods.json").write_text(
        json.dumps(audit_document, indent=2), encoding="utf-8"
    )
    (args.output / "selectors-all.txt").write_text(
        "".join(name + "\n" for name in sorted(all_selectors, key=lambda value: value.encode("utf-8"))),
        encoding="utf-8",
    )

    report = {
        "schema_version": 1,
        "expected_shard_count": expected_shards,
        "observed_shard_count": len(shard_results),
        "expected_type_count": int(manifest["total_type_count"]),
        "observed_unique_selector_count": len(all_selectors),
        "duplicate_selector_count_detected": duplicates,
        "raw_type_definition_count": int(manifest.get("raw_type_definition_count", manifest["total_type_count"])),
        "diagnostic_record_count": int(manifest.get("diagnostic_record_count", 0)),
        "diagnostic_missing_count": int(manifest.get("diagnostic_missing_count", 0)),
        "duplicate_type_name_count": int(manifest.get("duplicate_type_name_count", 0)),
        "same_assembly_duplicate_type_name_count": int(manifest.get("same_assembly_duplicate_type_name_count", 0)),
        "diagnostic_extra_count": int(manifest.get("diagnostic_extra_count", 0)),
        "root_type_mapping_count": int(manifest.get("root_type_mapping_count", 0)),
        "expected_root_source_count": expected_root_source_count,
        "duplicate_type_names": manifest.get("duplicate_type_names", []),
        "selected_type_coverage_record_count": len(merged_type_coverage),
        "selected_types_without_method_coverage": missing_coverage_types,
        "duplicate_type_coverage_records": duplicate_coverage_types,
        "selected_expected_metadata_method_count": selected_expected_methods,
        "selected_audited_metadata_method_count": selected_audited_methods,
        "selected_missing_metadata_method_count": selected_missing_methods,
        "selected_unexpected_metadata_method_count": selected_unexpected_methods,
        "recursive_type_name_warning_count": recursive_type_name_warning_count,
        "recursive_type_name_warning_shards": recursive_type_name_warning_shards,
        "function_pointer_warning_count": function_pointer_warning_count,
        "missing_primitive_type_warning_count": missing_primitive_type_warning_count,
        "selected_type_method_coverage_complete": (
            not missing_coverage_types
            and not duplicate_coverage_types
            and len(merged_type_coverage) == len(all_selectors)
            and selected_expected_methods == selected_audited_methods
            and selected_missing_methods == 0
            and selected_unexpected_methods == 0
        ),
        "failed_or_incomplete_shards": failed_shards,
        "shards": shard_results,
        "merged_source_file_count": copied_sources,
        "merged_source_bytes": source_bytes,
        "merged_reference_assembly_count": copied_references,
        "merged_reference_bytes": reference_bytes,
        "merged_selected_method_audit_records": len(merged_records),
        "selected_method_status_counts": dict(sorted(merged_statuses.items())),
        "selected_methods_with_codegen_or_stack_failures": len(semantic_failures),
        "selected_method_failure_samples": semantic_failures[:200],
        "source_path_collisions": sorted(set(collisions)),
        "integration_ready": False,
        "integration_gate_note": (
            "Merged C# output is not integrated into Unity Assets. A clean source screen is not "
            "proof of semantic equivalence. Unity 2018 compile, field-layout/GUID binding, "
            "scene/prefab validation, native comparisons, and runtime tests remain mandatory."
        ),
    }
    (args.output / "merge-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "expected_type_count": report["expected_type_count"],
        "observed_unique_selector_count": report["observed_unique_selector_count"],
        "duplicate_type_name_count": report["duplicate_type_name_count"],
        "same_assembly_duplicate_type_name_count": report["same_assembly_duplicate_type_name_count"],
        "diagnostic_missing_count": report["diagnostic_missing_count"],
        "diagnostic_extra_count": report["diagnostic_extra_count"],
        "root_type_mapping_count": report["root_type_mapping_count"],
        "expected_root_source_count": report["expected_root_source_count"],
        "selected_type_coverage_record_count": report["selected_type_coverage_record_count"],
        "selected_expected_metadata_method_count": selected_expected_methods,
        "selected_audited_metadata_method_count": selected_audited_methods,
        "selected_missing_metadata_method_count": selected_missing_methods,
        "selected_type_method_coverage_complete": report["selected_type_method_coverage_complete"],
        "recursive_type_name_warning_count": report["recursive_type_name_warning_count"],
        "recursive_type_name_warning_shards": report["recursive_type_name_warning_shards"],
        "function_pointer_warning_count": report["function_pointer_warning_count"],
        "missing_primitive_type_warning_count": report["missing_primitive_type_warning_count"],
        "failed_or_incomplete_shards": failed_shards,
        "merged_source_file_count": copied_sources,
        "merged_reference_assembly_count": copied_references,
        "merged_selected_method_audit_records": len(merged_records),
        "selected_method_status_counts": report["selected_method_status_counts"],
        "selected_methods_with_codegen_or_stack_failures": len(semantic_failures),
        "source_path_collisions": len(report["source_path_collisions"]),
        "integration_ready": False,
    }, indent=2))

    if (
        duplicates
        or len(all_selectors) != report["expected_type_count"]
        or failed_shards
        or collisions
        or report["diagnostic_missing_count"] > 0
        or report["diagnostic_extra_count"] > 0
        or report["same_assembly_duplicate_type_name_count"] > 0
        or report["root_type_mapping_count"] != report["expected_type_count"]
        or report["merged_source_file_count"] != report["expected_root_source_count"]
        or not report["selected_type_method_coverage_complete"]
        or report["recursive_type_name_warning_count"] > 0
        or report["recursive_type_name_warning_shards"]
    ):
        return 2
    if semantic_failures:
        return 3
    if len(shard_results) != expected_shards:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
