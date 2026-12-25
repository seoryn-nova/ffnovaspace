#!/usr/bin/env python3
"""Method-scoped static audit for recovered FFNOVA C# source.

This is a conservative screening tool. It extracts only the requested method body,
so unrelated members in the same generated type do not contaminate the result.
A clear result is not proof of runtime equivalence or valid Unity integration.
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
    "stack_category_mismatches": re.compile(
        r"//\s*IL_[^\n]*Expected\s+(?:Obj|Ref|VT|I4|F4|I8|F8|I|ByRef)", re.I
    ),
    "unsafe_read_calls": re.compile(r"\b(?:System\.Runtime\.CompilerServices\.)?Unsafe\.Read\b[^;]{0,256}\("),
    "unsafe_write_calls": re.compile(r"\b(?:System\.Runtime\.CompilerServices\.)?Unsafe\.Write\b[^;]{0,256}\("),
    "null_pointer_dereferences": re.compile(
        r"\*\s*\([^\n;]*?\*\s*\)\s*null"
    ),
    "raw_pointer_dereferences": re.compile(
        r"\*\s*\([^\n;]*?\*\s*\)\s*(?!null\b)"
    ),
    "native_static_fallbacks": re.compile(r"\(0uL\s*\+\s*\d+uL\)|\(nuint\)0u\s*\+\s*\(nuint\)\d+u"),
    "missing_static_data_placeholders": re.compile(r"Not supported:\s*data\(\)"),
    "excluded_method_bodies": re.compile(
        r'NotSupportedException\(\s*"Method body excluded by --recover-only\."\s*\)'
    ),
    "not_implemented_markers": re.compile(r"NotImplementedException|NotImplemented"),
}

MODIFIERS = re.compile(
    r"\b(?:public|private|protected|internal|static|virtual|override|unsafe|new|extern|async|sealed|partial)\b"
)


def skip_literal_or_comment(source: str, index: int) -> int | None:
    """Return the index after a C# comment/string/char, else None."""
    if source.startswith("//", index):
        end = source.find("\n", index + 2)
        return len(source) if end < 0 else end + 1
    if source.startswith("/*", index):
        end = source.find("*/", index + 2)
        return len(source) if end < 0 else end + 2

    cursor = index
    while cursor < len(source) and source[cursor] in "$@":
        cursor += 1
    if cursor < len(source) and source[cursor] in "\"'":
        quote = source[cursor]
        verbatim = "@" in source[index:cursor]
        cursor += 1
        while cursor < len(source):
            if source[cursor] == "\\" and not verbatim:
                cursor += 2
                continue
            if source[cursor] == quote:
                if verbatim and quote == '"' and cursor + 1 < len(source) and source[cursor + 1] == '"':
                    cursor += 2
                    continue
                return cursor + 1
            cursor += 1
    return None


def balanced_end(source: str, start: int, opening: str, closing: str) -> int | None:
    depth = 0
    cursor = start
    while cursor < len(source):
        skipped = skip_literal_or_comment(source, cursor)
        if skipped is not None:
            cursor = skipped
            continue
        char = source[cursor]
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return cursor + 1
        cursor += 1
    return None


def extract_method_bodies(source: str, method_name: str) -> list[tuple[str, str]]:
    """Find block-bodied C# method declarations by name and return signature/body."""
    token = re.compile(
        r"\b" + re.escape(method_name) + r"(?:\s*<[^{}\n;]*>)?\s*\("
    )
    found: list[tuple[str, str]] = []
    for match in token.finditer(source):
        line_start = source.rfind("\n", 0, match.start()) + 1
        prefix = source[line_start:match.start()]
        if not MODIFIERS.search(prefix):
            continue

        open_paren = source.find("(", match.start())
        close_paren = balanced_end(source, open_paren, "(", ")")
        if close_paren is None:
            continue

        cursor = close_paren
        # Allow generic constraints (where T : ...) before the method body.
        while cursor < len(source) and source[cursor].isspace():
            cursor += 1
        if source.startswith("where", cursor):
            brace = source.find("{", cursor, min(len(source), cursor + 1200))
        else:
            brace = cursor if cursor < len(source) and source[cursor] == "{" else -1
        if brace < 0:
            continue

        semicolon = source.find(";", cursor, brace)
        if semicolon >= 0:
            continue
        end = balanced_end(source, brace, "{", "}")
        if end is None:
            continue
        signature = source[line_start:close_paren].strip()
        body = source[brace:end]
        found.append((signature, body))
    return found


def extract_property_accessor_bodies(source: str, property_name: str, accessor_name: str) -> list[tuple[str, str]]:
    """Find block- or expression-bodied C# property accessors.

    ILSpy emits property getters/setters as accessors, not methods. This keeps
    static screening useful for selectors such as get_IsArabic or set_spriteResize.
    Auto-properties are represented by an empty, safe body and clearly labelled.
    """
    token = re.compile(r"\\b" + re.escape(property_name) + r"\\s*\\{")
    found: list[tuple[str, str]] = []
    for match in token.finditer(source):
        line_start = source.rfind("\\n", 0, match.start()) + 1
        prefix = source[line_start:match.start()]
        if not MODIFIERS.search(prefix):
            continue
        opening = source.find("{", match.start())
        end = balanced_end(source, opening, "{", "}")
        if end is None:
            continue
        block = source[opening:end]
        accessor = re.search(r"\\b" + re.escape(accessor_name) + r"\\b", block)
        if accessor is None:
            continue
        cursor = accessor.end()
        while cursor < len(block) and block[cursor].isspace():
            cursor += 1
        if cursor < len(block) and block[cursor] == "{":
            accessor_end = balanced_end(block, cursor, "{", "}")
            if accessor_end is None:
                continue
            body = block[cursor:accessor_end]
        elif block.startswith("=>", cursor):
            semi = block.find(";", cursor)
            if semi < 0:
                continue
            body = "{ " + block[cursor + 2:semi].strip() + "; }"
        elif cursor < len(block) and block[cursor] == ";":
            body = "{ /* auto-property accessor */ }"
        else:
            continue
        signature = (prefix + source[match.start():opening]).strip() + " " + accessor_name
        found.append((signature, body))
    return found


def find_type_files(root: Path, full_type_name: str) -> list[Path]:
    simple_name = full_type_name.rsplit(".", 1)[-1]
    candidates = []
    for path in sorted(root.rglob("*.cs")):
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if re.search(r"\bclass\s+" + re.escape(simple_name) + r"\b", source):
            # Namespace-qualified matching where a namespace declaration is present.
            namespace = full_type_name.rsplit(".", 1)[0] if "." in full_type_name else ""
            if not namespace or re.search(
                r"\bnamespace\s+" + re.escape(namespace) + r"\b", source
            ):
                candidates.append(path)
    return candidates


def audit(root: Path, selector: str) -> dict:
    if "::" not in selector:
        raise ValueError("Selector must use Namespace.Type::MethodName")
    type_name, method_name = selector.split("::", 1)
    files = find_type_files(root, type_name)

    extracted = []
    property_accessor = None
    property_name = None
    if method_name.startswith("get_"):
        property_accessor, property_name = "get", method_name[4:]
    elif method_name.startswith("set_"):
        property_accessor, property_name = "set", method_name[4:]

    for path in files:
        source = path.read_text(encoding="utf-8", errors="replace")
        if property_accessor is not None:
            matches = extract_property_accessor_bodies(source, property_name, property_accessor)
        else:
            matches = extract_method_bodies(source, method_name)
        for signature, body in matches:
            extracted.append((path, signature, body))

    if not extracted:
        return {
            "selector": selector,
            "quality": "NO_SOURCE",
            "file_count": len(files),
            "method_match_count": 0,
            "counts": {},
            "blocking_reasons": ["Requested method declaration/body was not found in recovered C# source."],
            "limitations": "Static screening only; no Unity compilation or runtime equivalence is implied.",
        }

    all_rows = []
    blocking_reasons = set()
    for path, signature, body in extracted:
        counts = {name: len(pattern.findall(body)) for name, pattern in PATTERNS.items()}
        reasons = []
        for name, count in counts.items():
            if not count:
                continue
            if name == "excluded_method_bodies":
                reasons.append("Requested body is still an excluded --recover-only stub.")
            elif name == "stack_category_mismatches":
                reasons.append("Generated C# contains unresolved evaluation-stack category mismatches.")
            elif name in ("unsafe_read_calls", "unsafe_write_calls", "raw_pointer_dereferences",
                          "null_pointer_dereferences", "native_static_fallbacks"):
                reasons.append("Generated method relies on raw pointers/static addresses requiring IL2CPP layout validation.")
            elif name in ("void_generic_arguments", "typedreference_generic_arguments",
                          "typedreference_fields", "typedreference_return_types"):
                reasons.append("Generated method contains an invalid TypedReference/void type use.")
            elif name == "missing_static_data_placeholders":
                reasons.append("Generated method contains unresolved static-data placeholders.")
            elif name == "not_implemented_markers":
                reasons.append("Generated method contains NotImplemented markers.")
        blocking_reasons.update(reasons)
        all_rows.append({
            "file": str(path.relative_to(root)),
            "signature": signature,
            "counts": counts,
            "blocking_reasons": reasons,
            "body_excerpt": body[:2400],
        })

    if len(extracted) != 1:
        blocking_reasons.add("Selector matched multiple method bodies; overload resolution is ambiguous.")

    return {
        "selector": selector,
        "quality": "BLOCKED" if blocking_reasons else "CLEAR_STATIC_SCREEN",
        "file_count": len(files),
        "method_match_count": len(extracted),
        "counts": all_rows[0]["counts"] if len(all_rows) == 1 else {},
        "blocking_reasons": sorted(blocking_reasons),
        "methods": all_rows,
        "limitations": "A clear static screen is not proof of correct semantics, Unity integration, field layout, or runtime behavior.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--selector", required=True, help="Namespace.Type::MethodName")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    report = audit(args.source_dir, args.selector)
    payload = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload)
    return 2 if report["quality"] != "CLEAR_STATIC_SCREEN" else 0


if __name__ == "__main__":
    raise SystemExit(main())
