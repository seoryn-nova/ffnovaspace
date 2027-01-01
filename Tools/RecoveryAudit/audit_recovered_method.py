#!/usr/bin/env python3
"""Method-scoped static audit for recovered FFNOVA C# source.

This is a conservative screening tool. It extracts only the requested method body,
so unrelated members in the same generated type do not contaminate the result.
A clear result is not proof of runtime equivalence or valid Unity integration.
"""
from __future__ import annotations

import argparse
import hashlib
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
    "unresolved_obfuscated_identifiers": re.compile(r"__OBFUSCATED_IDENTIFIER__"),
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


def normalize_csharp_unicode_escapes(source: str) -> str:
    """Decode C#/ILSpy Unicode escapes before matching obfuscated metadata names."""
    def decode(match: re.Match[str]) -> str:
        value = match.group(1) or match.group(2)
        return chr(int(value, 16))

    return re.sub(
        r"(?<!\\)\\u([0-9A-Fa-f]{4})|(?<!\\)\\U([0-9A-Fa-f]{8})",
        decode,
        source,
    )


def sanitize_ilspy_obfuscated_identifiers(source: str) -> str:
    """Replace unspellable obfuscated tokens in C# code, never inside literals/comments.

    String interpolation braces are syntax, so rewriting an identifier immediately
    before an interpolation brace can unbalance the containing method and contaminate
    every subsequent method audit. Keep the complete literal untouched; ordinary code
    tokens are sanitized and counted as blockers later.
    """
    placeholder = "__OBFUSCATED_IDENTIFIER__"
    patterns = (
        r"~[^\s<>;,()]+",
        r"\b[A-Za-z_]\w*}[^\s<>;,()]*",
        r"\b[A-Za-z_]\w*\`[^\s<>;,()]*",
        r"\b[A-Za-z_][A-Za-z0-9_]*[\x7f-\x9f][A-Za-z0-9_\x7f-\x9f]*",
    )

    def sanitize_code(chunk: str) -> str:
        for pattern in patterns:
            chunk = re.sub(pattern, placeholder, chunk)
        return chunk

    output: list[str] = []
    cursor = 0
    code_start = 0
    while cursor < len(source):
        skipped = skip_literal_or_comment(source, cursor)
        if skipped is None:
            cursor += 1
            continue
        output.append(sanitize_code(source[code_start:cursor]))
        output.append(source[cursor:skipped])
        cursor = skipped
        code_start = skipped

    output.append(sanitize_code(source[code_start:]))
    return "".join(output)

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
    boundary = r"\b" if method_name and (method_name[0].isalnum() or method_name[0] == "_") else ""
    token = re.compile(
        boundary + re.escape(method_name) + r"(?:\s*<[^{}\n;]*>)?\s*\("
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


def find_type_files(root: Path, full_type_name: str) -> list[Path]:
    # IL2CPP nested type names use '+', while decompiled C# declares the
    # nested class by its local name inside the containing type.
    outer_type, separator, nested_name = full_type_name.partition("+")
    simple_name = nested_name.rsplit("+", 1)[-1] if separator else outer_type.rsplit(".", 1)[-1]
    namespace = outer_type.rsplit(".", 1)[0] if "." in outer_type else ""
    candidates = []
    for path in sorted(root.rglob("*.cs")):
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        searchable_source = normalize_csharp_unicode_escapes(source)
        if re.search(r"\bclass\s+" + re.escape(simple_name) + r"\b", searchable_source):
            if not namespace or re.search(
                r"\bnamespace\s+" + re.escape(namespace) + r"\b", searchable_source
            ):
                candidates.append(path)
    return candidates


def scope_to_nested_type(source: str, full_type_name: str) -> str:
    """Limit method lookup to the requested compiler-generated nested C# type.

    ILSpy emits nested iterator/closure classes into the outer type's file. A
    name-only search over that file incorrectly sees every MoveNext/Dispose/
    Reset method and reports overload ambiguity. Scope one class body per '+'
    segment before extracting the selected method.
    """
    parts = full_type_name.split("+")[1:]
    scoped = source
    for nested_name in parts:
        simple_name = nested_name.rsplit(".", 1)[-1]
        declaration = re.compile(
            r"\bclass\s+" + re.escape(simple_name) + r"(?=\s|:|\{)"
        )
        match = declaration.search(scoped)
        if match is None:
            return ""
        opening = scoped.find("{", match.end())
        if opening < 0:
            return ""
        end = balanced_end(scoped, opening, "{", "}")
        if end is None:
            return ""
        scoped = scoped[opening + 1:end - 1]
    return scoped


def normalize_signature(signature: str) -> str:
    """Normalize whitespace for exact signature-substring matching."""
    return " ".join(signature.split())



def normalize_pointer_type(type_name: str) -> str:
    value = type_name.strip()
    value = re.sub(r"\b(?:class|valuetype)\s+", "", value)
    value = re.sub(r"\[[^\]]+\]", "", value)
    value = value.replace("&", "").replace("*", "").strip()
    aliases = {
        "bool": "System.Boolean", "byte": "System.Byte", "sbyte": "System.SByte",
        "short": "System.Int16", "ushort": "System.UInt16", "int": "System.Int32",
        "uint": "System.UInt32", "long": "System.Int64", "ulong": "System.UInt64",
        "float": "System.Single", "double": "System.Double",
        "string": "System.String", "object": "System.Object",
    }
    return aliases.get(value, value)


def _split_top_level_parameters(parameters: str) -> list[str]:
    """Split a method parameter list without splitting generic type arguments."""
    if not parameters.strip():
        return []
    pieces: list[str] = []
    start = 0
    angle = square = paren = 0
    for index, char in enumerate(parameters):
        if char == "<":
            angle += 1
        elif char == ">":
            angle = max(0, angle - 1)
        elif char == "[":
            square += 1
        elif char == "]":
            square = max(0, square - 1)
        elif char == "(":
            paren += 1
        elif char == ")":
            paren = max(0, paren - 1)
        elif char == "," and angle == 0 and square == 0 and paren == 0:
            pieces.append(parameters[start:index].strip())
            start = index + 1
    pieces.append(parameters[start:].strip())
    return [piece for piece in pieces if piece]


def _raw_il_header_matches_signature(header: str, signature_contains: str) -> bool:
    """Match a raw IL overload by parameter count and short parameter type names."""
    signature_open = signature_contains.find("(")
    signature_close = signature_contains.rfind(")")
    # IL generic constraints can contain their own parentheses before
    # the actual method parameter list, e.g.
    # CreateUI<(GCommon.UIBaseController) T> (Transform root, string path).
    # Use the final parenthesized list in the method header, not the first
    # constraint group, when disambiguating overloads.
    header_open = header.rfind("(")
    header_close = header.rfind(")")
    if (signature_open < 0 or signature_close <= signature_open
            or header_open < 0 or header_close <= header_open):
        return False

    csharp_parameters = _split_top_level_parameters(
        signature_contains[signature_open + 1:signature_close]
    )
    il_parameters = _split_top_level_parameters(header[header_open + 1:header_close])
    if len(csharp_parameters) != len(il_parameters):
        return False

    tokens = re.findall(
        r"\b[A-Z][A-Za-z0-9_]*\b|\b(?:string|bool|byte|sbyte|short|ushort|int|uint|long|ulong|float|double|object)\b",
        ",".join(csharp_parameters),
    )

    # Generic method parameter names are placeholders, not concrete argument
    # types in raw IL. For example DataType in List<DataType> becomes !!0 in
    # the .method header. Exclude every parameter declared on the method name,
    # not only single-letter T.
    generic_declaration = re.search(
        r"\b[A-Za-z_][A-Za-z0-9_]*\s*<([^<>]+)>\s*\(",
        signature_contains,
    )
    generic_parameter_names = set()
    if generic_declaration:
        generic_parameter_names = {
            name.strip()
            for name in _split_top_level_parameters(generic_declaration.group(1))
        }
    tokens = [
        token for token in tokens
        if token not in generic_parameter_names
        and not (len(token) == 1 and token.isupper())
    ]
    if not tokens:
        # A zero-parameter signature (Show(), Start(), etc.) is unambiguous
        # once the declaring type and method name have been matched. C# cannot
        # overload solely by return type, so zero args on both sides is valid.
        return len(csharp_parameters) == 0 and len(il_parameters) == 0

    header_identifiers = {
        token.casefold()
        for token in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", header)
    }
    aliases = {
        "string": {"string", "system.string"},
        "bool": {"bool", "boolean"},
        "byte": {"byte", "uint8"},
        "sbyte": {"sbyte", "int8"},
        "short": {"short", "int16"},
        "ushort": {"ushort", "uint16"},
        "int": {"int", "int32"},
        "uint": {"uint", "uint32"},
        "long": {"long", "int64"},
        "ulong": {"ulong", "uint64"},
        "float": {"float", "float32"},
        "double": {"double", "float64"},
        "object": {"object"},
    }
    return all(
        bool(aliases.get(token.casefold(), {token.casefold()}).intersection(header_identifiers))
        for token in tokens
    )


def extract_raw_il_method(
    raw_il: str,
    type_name: str,
    method_name: str,
    signature_contains: str | None = None,
) -> str | None:
    """Extract one exact raw IL method; disambiguate overloads by parameter types."""
    raw_il = normalize_csharp_unicode_escapes(raw_il)
    simple_type = type_name.rsplit("+", 1)[-1].rsplit(".", 1)[-1]
    endings = []
    offset = 0
    for line in raw_il.splitlines(keepends=True):
        if "end of method" in line:
            # Match the complete declaring type and method token. Substring
            # matching incorrectly treats LoadCSV as LoadCSVNoCache/CapSize,
            # OpenFriendWindow as its Reunion/Relationship variants, and Start
            # as StartGame/StartLauncher.
            marker = line.split("end of method", 1)[1].strip()
            declaring_type, separator, ending_name = marker.rpartition("::")
            declaring_type = declaring_type.strip().strip("'")
            ending_name = ending_name.strip()
            simple_ending_type = declaring_type.rsplit("+", 1)[-1].rsplit(".", 1)[-1]
            if separator and simple_ending_type == simple_type and ending_name == method_name:
                endings.append((offset, offset + len(line)))
        offset += len(line)

    candidates = []
    for end_start, end_after in endings:
        method_start = raw_il.rfind(".method", 0, end_start)
        if method_start < 0:
            continue
        method_text = raw_il[method_start:end_after]
        body_start = method_text.find("{")
        header = method_text if body_start < 0 else method_text[:body_start]
        if signature_contains is not None and not _raw_il_header_matches_signature(header, signature_contains):
            continue
        candidates.append(method_text)

    return candidates[0] if len(candidates) == 1 else None


def normalize_field_identifier(name: str) -> str:
    """Normalize IL2CPP/ILSpy field names for conservative local-to-field matching."""
    value = name.strip().strip(chr(39) + chr(34))
    generated = re.fullmatch(r"<(?P<name>.+)>__\d+", value)
    if generated:
        value = generated.group("name")
    return re.sub(r"[^A-Za-z0-9_]", "", value).replace("_", "").casefold()


def count_raw_il_field_addresses(raw_il_method: str) -> dict[tuple[str, str], int]:
    """Count typed ldflda field identities, not merely same-typed addresses."""
    from collections import Counter

    counts = Counter()
    for line in raw_il_method.splitlines():
        if "ldflda " not in line:
            continue
        operand = line.split("ldflda ", 1)[1].split("//", 1)[0].strip()
        owner = re.search(r"\s+\S+::", operand)
        if owner is None:
            continue
        field_type = normalize_pointer_type(operand[:owner.start()].strip())
        field_name = normalize_field_identifier(operand[owner.end():].strip())
        if field_type and field_name:
            counts[(field_type, field_name)] += 1
    return dict(counts)


def count_csharp_byref_pointer_fields(body: str) -> dict[tuple[str, str], int]:
    """Find pointer-shaped ref locals and retain their normalized field-variable identity."""
    from collections import Counter

    pattern = re.compile(
        r"\bref\s+[A-Za-z_][\w.<>]*\s+(?P<name>[A-Za-z_]\w*)\s*=\s*ref\s*"
        r"\*\s*\(\s*(?P<type>[A-Za-z_][\w.<>]*)\s*\*"
    )
    return dict(Counter(
        (
            normalize_pointer_type(match.group("type")),
            normalize_field_identifier(match.group("name")),
        )
        for match in pattern.finditer(body)
    ))


PRELOAD_MOVE_NEXT_SELECTOR = "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext"
PRELOAD_MOVE_NEXT_NATIVE_SHA256 = "d3b693b21b49a3018bc4fc04cea9483727e7996c99c464115b11d0511f1b068d"
PRELOAD_MOVE_NEXT_NATIVE_SIZE = 1948
PRELOAD_MOVE_NEXT_NATIVE_BASE = 0x01F6641C
PRELOAD_MOVE_NEXT_NATIVE_CALL_TARGET = 0x01F87E58
PRELOAD_MOVE_NEXT_NATIVE_INSTRUCTIONS = {
    # First out-argument pair: Object at this+48, Boolean at this+44.
    0x348: "3020a5e5",  # str r2, [r5, #48]!
    0x350: "0560a0e1",  # mov r6, r5
    0x358: "042066e5",  # strb r2, [r6, #-4]!
    0x3B4: "0620a0e1",  # mov r2, r6
    0x3B8: "0530a0e1",  # mov r3, r5
    0x3BC: "9e8500eb",  # bl GetPreloadResouce
    # Second out-argument pair: Object at this+68, Boolean at this+64.
    0x594: "4420a5e5",  # str r2, [r5, #68]!
    0x59C: "0560a0e1",  # mov r6, r5
    0x5A8: "042066e5",  # strb r2, [r6, #-4]!
    0x604: "0620a0e1",  # mov r2, r6
    0x608: "0530a0e1",  # mov r3, r5
    0x60C: "0a8500eb",  # bl GetPreloadResouce
}


def validate_preload_resource_native_field_addresses(
    selector: str,
    body: str,
    raw_il_method: str | None,
    native_method_binary: Path | None,
    expected_sha256: str = PRELOAD_MOVE_NEXT_NATIVE_SHA256,
) -> dict:
    """Prove four ILSpy ref-to-field pointers against the exact ARMv7 method bytes.

    This is deliberately limited to one exact iterator method and one pinned
    original native function. It is not a general same-type pointer exemption.
    """
    if selector != PRELOAD_MOVE_NEXT_SELECTOR or raw_il_method is None or native_method_binary is None:
        return {}

    csharp_patterns = (
        r"\bref\s+UnityEngine\.Object\s+reference\s*=\s*ref\s*\*\s*\(\s*UnityEngine\.Object\s*\*\s*\)\s*\(\s*\(int\)\s*this\s*\+\s*48\s*\)\s*;",
        r"\bref\s+bool\s+reference2\s*=\s*ref\s*\*\s*\(\s*bool\s*\*\s*\)\s*\(\s*\(int\)\s*\(\s*ref\s+reference\s*\)\s*\+\s*-4\s*\)\s*;",
        r"\bref\s+UnityEngine\.Object\s+reference3\s*=\s*ref\s*\*\s*\(\s*UnityEngine\.Object\s*\*\s*\)\s*\(\s*\(int\)\s*this\s*\+\s*68\s*\)\s*;",
        r"\bref\s+bool\s+reference4\s*=\s*ref\s*\*\s*\(\s*bool\s*\*\s*\)\s*\(\s*\(int\)\s*\(\s*ref\s+reference3\s*\)\s*\+\s*-4\s*\)\s*;",
    )
    if any(len(re.findall(pattern, body)) != 1 for pattern in csharp_patterns):
        return {}

    raw_fields = count_raw_il_field_addresses(raw_il_method)
    if raw_fields.get(("System.Boolean", "havepreloaded")) != 2:
        return {}
    if raw_fields.get(("UnityEngine.Object", "loaded")) != 2:
        return {}
    required_il = (
        "'<have_preloaded>__2'",
        "'<loaded>__2'",
        "'<have_preloaded>__4'",
        "'<loaded>__4'",
        "callvirt instance void GCommon.ResourceManager::GetPreloadResouce(valuetype GCommon.ResourceID, bool&, class [UnityEngine.CoreModule]UnityEngine.Object&)",
    )
    if any(raw_il_method.count(token) < (2 if token.startswith("callvirt") else 1) for token in required_il):
        return {}

    try:
        code = native_method_binary.read_bytes()
    except OSError:
        return {}
    if len(code) != PRELOAD_MOVE_NEXT_NATIVE_SIZE:
        return {}
    digest = hashlib.sha256(code).hexdigest()
    if digest != expected_sha256:
        return {}

    for offset, expected_hex in PRELOAD_MOVE_NEXT_NATIVE_INSTRUCTIONS.items():
        if code[offset:offset + 4].hex() != expected_hex:
            return {}

    # Decode both ARM BL instructions and prove they target the known native
    # GetPreloadResouce body (not an adjacent or similarly typed function).
    branch_offsets = (0x3BC, 0x60C)
    for offset in branch_offsets:
        word = int.from_bytes(code[offset:offset + 4], "little")
        if (word & 0x0F000000) != 0x0B000000:
            return {}
        immediate = word & 0x00FFFFFF
        if immediate & 0x00800000:
            immediate -= 0x01000000
        target = (PRELOAD_MOVE_NEXT_NATIVE_BASE + offset + 8 + (immediate << 2)) & 0xFFFFFFFF
        if target != PRELOAD_MOVE_NEXT_NATIVE_CALL_TARGET:
            return {}

    return {
        "validated_references": 4,
        "native_method_sha256": digest,
        "native_method_size": len(code),
        "native_method_address": f"0x{PRELOAD_MOVE_NEXT_NATIVE_BASE:08X}",
        "callee_address": f"0x{PRELOAD_MOVE_NEXT_NATIVE_CALL_TARGET:08X}",
        "verified_fields": [
            {"field": "<have_preloaded>__2", "type": "System.Boolean", "this_offset": 44, "register": "r2", "call_site": "0x01F667D8"},
            {"field": "<loaded>__2", "type": "UnityEngine.Object", "this_offset": 48, "register": "r3", "call_site": "0x01F667D8"},
            {"field": "<have_preloaded>__4", "type": "System.Boolean", "this_offset": 64, "register": "r2", "call_site": "0x01F66A28"},
            {"field": "<loaded>__4", "type": "UnityEngine.Object", "this_offset": 68, "register": "r3", "call_site": "0x01F66A28"},
        ],
    }


def audit(root: Path, selector: str, signature_contains: str | None = None, raw_il_file: Path | None = None, native_method_binary: Path | None = None, expected_native_sha256: str = PRELOAD_MOVE_NEXT_NATIVE_SHA256) -> dict:
    if "::" not in selector:
        raise ValueError("Selector must use Namespace.Type::MethodName")
    type_name, method_name = selector.split("::", 1)
    files = find_type_files(root, type_name)

    extracted = []
    csharp_method_name = method_name
    constructor_kind = None
    if method_name in (".ctor", ".cctor"):
        # IL2CPP names constructors .ctor/.cctor, while C# spells both with
        # the declaring type name (e.g. public UIBaseScene() / static UIBaseScene()).
        csharp_method_name = type_name.rsplit("+", 1)[-1].rsplit(".", 1)[-1]
        constructor_kind = method_name
    for path in files:
        source = normalize_csharp_unicode_escapes(
            path.read_text(encoding="utf-8", errors="replace")
        )
        if "+" in type_name:
            source = scope_to_nested_type(source, type_name)
        source = sanitize_ilspy_obfuscated_identifiers(source)
        matches = extract_method_bodies(source, csharp_method_name)
        for signature, body in matches:
            if constructor_kind == ".ctor" and re.search(r"\bstatic\b", signature):
                continue
            if constructor_kind == ".cctor" and not re.search(r"\bstatic\b", signature):
                continue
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

    candidate_signatures = [signature for _, signature, _ in extracted]
    candidate_method_match_count = len(extracted)
    if signature_contains:
        needle = normalize_signature(signature_contains)
        extracted = [
            row for row in extracted
            if needle in normalize_signature(row[1])
        ]
        if not extracted:
            return {
                "selector": selector,
                "quality": "NO_SIGNATURE_MATCH",
                "file_count": len(files),
                "method_match_count": 0,
                "candidate_method_match_count": candidate_method_match_count,
                "signature_filter": signature_contains,
                "candidate_signatures": candidate_signatures,
                "counts": {},
                "blocking_reasons": [
                    "Method name was found, but no recovered declaration matched --signature-contains."
                ],
                "limitations": "Static screening only; no Unity compilation or runtime equivalence is implied.",
            }

    raw_il_validation = "not_requested"
    raw_il_method = None
    raw_il_text = None
    if raw_il_file is not None:
        try:
            raw_il_text = raw_il_file.read_text(encoding="utf-8", errors="replace")
            raw_il_method = extract_raw_il_method(raw_il_text, type_name, method_name, signature_contains)
            raw_il_validation = "method_matched" if raw_il_method is not None else "method_not_uniquely_matched"
        except OSError:
            raw_il_validation = "file_unavailable"

    raw_il_field_addresses = count_raw_il_field_addresses(raw_il_method) if raw_il_method else {}
    all_rows = []
    blocking_reasons = set()
    for path, signature, body in extracted:
        counts = {name: len(pattern.findall(body)) for name, pattern in PATTERNS.items()}
        raw_pointer_count_before_validation = counts["raw_pointer_dereferences"]
        validated_field_address_refs = 0
        validated_field_address_fields = []
        if raw_il_method is not None:
            csharp_byref_counts = count_csharp_byref_pointer_fields(body)
            for field_identity, ref_count in csharp_byref_counts.items():
                matched = min(ref_count, raw_il_field_addresses.get(field_identity, 0))
                validated_field_address_refs += matched
                if matched:
                    validated_field_address_fields.append({
                        "type": field_identity[0],
                        "normalized_field_name": field_identity[1],
                        "matched_references": matched,
                    })
            counts["raw_pointer_dereferences"] = max(
                0, raw_pointer_count_before_validation - validated_field_address_refs
            )
        native_field_address_proof = validate_preload_resource_native_field_addresses(
            selector, body, raw_il_method, native_method_binary, expected_native_sha256
        )
        native_validated_refs = int(native_field_address_proof.get("validated_references", 0))
        validated_field_address_refs += native_validated_refs
        counts["raw_pointer_dereferences"] = max(
            0, raw_pointer_count_before_validation - validated_field_address_refs
        )
        counts["validated_managed_field_address_refs"] = validated_field_address_refs
        counts["raw_pointer_dereferences_before_field_address_validation"] = raw_pointer_count_before_validation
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
            elif name == "unresolved_obfuscated_identifiers":
                reasons.append(
                    "Method body exists, but ILSpy emitted obfuscated type/member identifiers "
                    "that are not valid compilable C#; resolve or safely rename them from metadata."
                )
        blocking_reasons.update(reasons)
        all_rows.append({
            "file": str(path.relative_to(root)),
            "signature": signature,
            "counts": counts,
            "raw_il_validation": raw_il_validation,
            "raw_il_field_addresses": {
                f"{field_type}|{field_name}": count
                for (field_type, field_name), count in raw_il_field_addresses.items()
            } if raw_il_method is not None else {},
            "validated_managed_field_address_fields": validated_field_address_fields,
            "native_field_address_proof": native_field_address_proof,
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
        "candidate_method_match_count": candidate_method_match_count,
        "signature_filter": signature_contains,
        "candidate_signatures": candidate_signatures if signature_contains else [],
        "counts": all_rows[0]["counts"] if len(all_rows) == 1 else {},
        "blocking_reasons": sorted(blocking_reasons),
        "methods": all_rows,
        "raw_il_file": str(raw_il_file) if raw_il_file is not None else None,
        "raw_il_validation": raw_il_validation,
        "native_field_address_proof": all_rows[0].get("native_field_address_proof", {}) if len(all_rows) == 1 else {},
        "limitations": "Generic raw byref exemptions require exact typed ldflda identity matches. The LoadPreloadResource iterator exemption additionally requires matching C# ref expressions, exact raw IL field names/signature, and the pinned ARMv7 native function SHA-256 plus instruction/call-target checks. A clear static screen is not proof of Unity integration or runtime behavior.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--selector", required=True, help="Namespace.Type::MethodName")
    parser.add_argument(
        "--signature-contains",
        default=None,
        help="Optional normalized C# declaration substring to select one overload.",
    )
    parser.add_argument(
        "--raw-il-file",
        type=Path,
        default=None,
        help="Optional ILSpy raw IL file used to validate decompiler-rendered ref-to-field addresses.",
    )
    parser.add_argument(
        "--native-method-binary",
        type=Path,
        default=None,
        help="Optional exact ARMv7 native method bytes for a method-specific field-address proof.",
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    report = audit(
        args.source_dir, args.selector, args.signature_contains, args.raw_il_file,
        args.native_method_binary
    )
    payload = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload)
    return 2 if report["quality"] != "CLEAR_STATIC_SCREEN" else 0


if __name__ == "__main__":
    raise SystemExit(main())
