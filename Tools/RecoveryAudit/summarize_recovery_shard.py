#!/usr/bin/env python3
"""Summarize selected-method recovery coverage for one MC2IL type shard."""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--selectors", type=Path, required=True)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    selected = {
        line.strip()
        for line in args.selectors.read_text(encoding="utf-8-sig").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    if not selected:
        raise SystemExit("The selector shard is empty.")

    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    records = audit.get("Methods")
    if not isinstance(records, list):
        raise SystemExit("recovery-audit.json is missing the Methods array.")

    chosen = [
        row for row in records
        if row.get("Assembly") == "Assembly-CSharp" and row.get("Type") in selected
    ]
    status_counts = collections.Counter(row.get("Status", "UNKNOWN") for row in chosen)
    types_with_methods = {row.get("Type") for row in chosen}
    failed = [
        {
            "type": row.get("Type"),
            "method": row.get("Method"),
            "status": row.get("Status"),
            "detail": row.get("Detail"),
            "analysis_warnings": row.get("AnalysisWarnings", []),
        }
        for row in chosen
        if row.get("Status") in {
            "AnalysisOrCodegenFailed",
            "GeneratedWithNotImplemented",
        } or row.get("CilStackAuditFailed") is True
    ]
    sources = sorted(args.source_dir.rglob("*.cs")) if args.source_dir.exists() else []
    source_bytes = sum(path.stat().st_size for path in sources)

    summary = {
        "schema_version": 1,
        "selected_type_count": len(selected),
        "selected_type_names": sorted(selected),
        "types_with_method_audit_records": len(types_with_methods),
        "types_without_method_audit_records": sorted(selected - types_with_methods),
        "selected_method_audit_record_count": len(chosen),
        "method_status_counts": dict(sorted(status_counts.items())),
        "selected_methods_with_codegen_or_stack_failures": len(failed),
        "failure_samples": failed[:200],
        "source_file_count": len(sources),
        "source_bytes": source_bytes,
        "source_directory": str(args.source_dir),
        "source_screen": "See adjacent csharp-quality-report.json; static pattern screening does not establish behavioral equivalence.",
        "integration_ready": False,
        "integration_gate_note": (
            "This artifact is recovery evidence only. Do not copy these files into Unity Assets "
            "until per-method semantic review, source compilation against Unity 2018.4.11f1, "
            "GUID/serialized-field validation, and runtime tests pass."
        ),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "selected_type_count": summary["selected_type_count"],
        "selected_method_audit_record_count": summary["selected_method_audit_record_count"],
        "method_status_counts": summary["method_status_counts"],
        "selected_methods_with_codegen_or_stack_failures": summary["selected_methods_with_codegen_or_stack_failures"],
        "source_file_count": summary["source_file_count"],
        "integration_ready": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
