#!/usr/bin/env python3
"""Validate a nested IL2CPP constructor intentionally omitted as an implicit C# default ctor."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from audit_recovered_method import extract_method_bodies, find_type_files


def audit(source_dir: Path, recovery_audit_path: Path, type_name: str,
          native_pointer: str, raw_bytes: int, isil_count: int, cil_count: int) -> dict:
    simple_name = type_name.rsplit("+", 1)[-1]
    files = find_type_files(source_dir, type_name)
    report = {
        "selector": type_name + "::.ctor()",
        "quality": "BLOCKED",
        "file_count": len(files),
        "method_match_count": 0,
        "native_pointer": native_pointer,
        "blocking_reasons": [],
        "evidence": {},
        "limitations": "This recognizes only a compiler-suppressed parameterless constructor with exact native/CIL proof. It does not prove the containing type is Unity-ready."
    }

    if len(files) != 1:
        report["blocking_reasons"].append(
            "Expected exactly one source file containing the requested nested type."
        )
        return report

    source = files[0].read_text(encoding="utf-8", errors="replace")
    if not re.search(r"\bclass\s+" + re.escape(simple_name) + r"\b", source):
        report["blocking_reasons"].append("Nested C# type declaration was not found.")
        return report

    # C# spells a constructor with its declaring type name, not IL2CPP's .ctor.
    explicit = extract_method_bodies(source, simple_name)
    if explicit:
        report["blocking_reasons"].append(
            "An explicit constructor body exists; this specialized implicit-ctor path must not be used."
        )
        report["method_match_count"] = len(explicit)
        return report

    recovery = json.loads(recovery_audit_path.read_text(encoding="utf-8"))
    matches = [
        row for row in recovery.get("Methods", [])
        if row.get("Type") == type_name
        and row.get("NativePointer") == native_pointer
        and row.get("Method", "").endswith(type_name + "::.ctor()")
    ]
    if len(matches) != 1:
        report["blocking_reasons"].append(
            "Expected exactly one matching native .ctor recovery record."
        )
        return report

    method = matches[0]
    observed = {
        "status": method.get("Status"),
        "native_pointer": method.get("NativePointer"),
        "raw_machine_code_bytes": method.get("RawMachineCodeBytes"),
        "isil_instruction_count": method.get("IsilInstructionCount"),
        "cil_instruction_count": method.get("CilInstructionCount"),
        "not_implemented_instruction_count": method.get("NotImplementedInstructionCount"),
        "cil_stack_audit_failed": method.get("CilStackAuditFailed"),
        "analysis_warnings": method.get("AnalysisWarnings", []),
        "source_type_file": str(files[0].relative_to(source_dir)),
        "explicit_csharp_constructor_bodies": 0,
    }
    report["evidence"] = observed

    expected = {
        "Status": "Generated",
        "NativePointer": native_pointer,
        "RawMachineCodeBytes": raw_bytes,
        "IsilInstructionCount": isil_count,
        "CilInstructionCount": cil_count,
        "NotImplementedInstructionCount": 0,
        "CilStackAuditFailed": False,
    }
    for key, value in expected.items():
        if method.get(key) != value:
            report["blocking_reasons"].append(
                f"Constructor recovery proof mismatch for {key}: expected {value!r}, got {method.get(key)!r}."
            )

    if method.get("AnalysisWarnings"):
        report["blocking_reasons"].append("Native constructor has analysis warnings.")

    if not report["blocking_reasons"]:
        report["quality"] = "TRIVIAL_DEFAULT_CONSTRUCTOR"
        report["method_match_count"] = 1
        report["blocking_reasons"] = []
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--recovery-audit", type=Path, required=True)
    parser.add_argument("--type", dest="type_name", required=True)
    parser.add_argument("--pointer", required=True)
    parser.add_argument("--raw-bytes", type=int, required=True)
    parser.add_argument("--isil", type=int, required=True)
    parser.add_argument("--cil", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    result = audit(
        args.source_dir, args.recovery_audit, args.type_name,
        args.pointer, args.raw_bytes, args.isil, args.cil
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["quality"] == "TRIVIAL_DEFAULT_CONSTRUCTOR" else 2


if __name__ == "__main__":
    raise SystemExit(main())
