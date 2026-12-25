#!/usr/bin/env python3
"""Static quality gate for scoped MC2IL C# recovery artifacts.

This is a conservative source-screening tool, not a proof of semantic correctness.
It detects signatures that are plainly unusable or require IL-level review.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PATTERNS = {
    "void_generic_arguments": re.compile(r"\b[A-Za-z_][\w.]*\s*<\s*void\s*>"),
    "typedreference_generic_arguments": re.compile(
        r"\b(?:Dictionary|List|IList|ICollection|IEnumerable|IReadOnlyList|"
        r"IReadOnlyDictionary|HashSet|Queue|Stack)\s*<[^;\n]*?\bTypedReference\b"
    ),
    "typedreference_fields": re.compile(
        r"(?m)^\s*(?:public|private|protected|internal)\s+"
        r"(?:(?:static|readonly|unsafe|volatile|const)\s+)*TypedReference(?:\s*\[\])?\s+"
        r"[A-Za-z_][\w]*\s*(?:=\s*[^;]+)?;"
    ),
    "typedreference_return_types": re.compile(
        r"(?m)^\s*(?:public|private|protected|internal)\s+"
        r"(?:(?:static|virtual|override|unsafe|extern|async)\s+)*TypedReference\s+[A-Za-z_][\w]*\s*\("
    ),
    "stack_category_mismatch_comments": re.compile(
        r"Expected\s+(?:Obj|Ref|VT|I4|F4|I8|F8),\s+but\s+got\s+(?:Obj|Ref|VT|I4|F4|I8|F8)",
        re.I,
    ),
    "unsafe_read_calls": re.compile(r"\bUnsafe\.Read\s*<"),
    "null_pointer_dereferences": re.compile(
        r"\*\s*\(\s*(?:u?int|nint|float|double|byte|sbyte)\s*\*\s*\)\s*null"
    ),
    "missing_static_data_placeholders": re.compile(r"Not supported:\s*data\(\)"),
    "excluded_method_bodies": re.compile(
        r'NotSupportedException\(\s*"Method body excluded by --recover-only\."\s*\)'
    ),
    "raw_unsafe_pointer_expressions": re.compile(r"\(\(nuint\)0u\s*\+\s*\(nuint\)\d+u\)"),
    "native_pointer_fallbacks": re.compile(r"\bIntPtr\b"),
}


def audit(source_dir: Path) -> dict:
    files = sorted(source_dir.rglob("*.cs"))
    totals = {name: 0 for name in PATTERNS}
    file_rows = []

    for path in files:
        source = path.read_text(encoding="utf-8", errors="replace")
        counts = {name: len(pattern.findall(source)) for name, pattern in PATTERNS.items()}
        for name, count in counts.items():
            totals[name] += count
        file_rows.append({
            "file": str(path.relative_to(source_dir)),
            "bytes": path.stat().st_size,
            "counts": counts,
        })

    empty_files = [path for path in files if path.stat().st_size == 0]
    non_empty_files = [path for path in files if path.stat().st_size > 0]

    blockers = []
    if empty_files:
        blockers.append(f"{len(empty_files)} C# source file(s) are empty; file presence alone is not recovered output.")
    if totals["void_generic_arguments"]:
        blockers.append("A generic type uses void as a type argument; this is invalid C#.")
    if totals["typedreference_generic_arguments"]:
        blockers.append("System.TypedReference is used as a generic type argument; this cannot be integrated as an ordinary C# generic.")
    if totals["typedreference_fields"]:
        blockers.append("System.TypedReference is emitted as a field; this is not a valid ordinary C# field declaration.")
    if totals["typedreference_return_types"]:
        blockers.append("System.TypedReference is emitted as a method return type; validate the IL type mapping before integration.")
    if totals["missing_static_data_placeholders"]:
        blockers.append("Static data contains unsupported placeholders; required field values are not recovered.")
    if totals["stack_category_mismatch_comments"]:
        blockers.append("Generated CIL contains unresolved evaluation-stack category mismatches.")
    if totals["unsafe_read_calls"]:
        blockers.append("Generated source contains raw Unsafe.Read operations; field/type layout requires IL-level verification.")
    if totals["null_pointer_dereferences"]:
        blockers.append("Generated source contains null-pointer dereferences.")

    if not non_empty_files:
        quality = "NO_SOURCE"
    elif blockers:
        quality = "BLOCKED"
    else:
        quality = "INSPECT_MANUALLY"

    return {
        "quality": quality,
        "source_file_count": len(files),
        "non_empty_source_file_count": len(non_empty_files),
        "empty_source_files": [str(path.relative_to(source_dir)) for path in empty_files],
        "source_bytes": sum(path.stat().st_size for path in files),
        "totals": totals,
        "blocking_reasons": blockers,
        "files": file_rows,
        "scope_note": "Excluded method bodies are expected in --recover-only output; their presence does not count as a recovery failure.",
        "limitations": "Static pattern screening only. A non-blocked result does not prove successful Unity compilation, complete CIL semantics, or behavioral equivalence.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    report = audit(args.source_dir)
    payload = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload)
    return 2 if report["quality"] in {"NO_SOURCE", "BLOCKED"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
