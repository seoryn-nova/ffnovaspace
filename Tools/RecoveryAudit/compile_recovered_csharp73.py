#!/usr/bin/env python3
"""Compile merged recovered source using the Unity 2018-era C# 7.3 language level.

This is a source/compiler compatibility gate against .NET Framework 4.7.2 reference
assemblies and recovered game/Unity dependency metadata. It is not a Unity Editor
compile and does not prove runtime or native behavior equivalence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

EXCLUDED_FRAMEWORK_ASSEMBLIES = {
    "mscorlib",
    "netstandard",
    "system",
    "system.core",
    "system.data",
    "system.drawing",
    "system.numerics",
    "system.runtime",
    "system.runtime.extensions",
    "system.runtime.interopservices",
    "system.runtime.serialization",
    "system.threading",
    "system.threading.tasks",
    "system.xml",
    "system.xml.linq",
    "system.configuration",
    "system.security",
    "system.transactions",
    "system.web",
    "system.windows.forms",
    "system.enterpriseservices",
    "system.directoryservices",
    "system.management",
    "system.messaging",
    "microsoft.csharp",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--reference-dir", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--configuration", default="Release")
    args = parser.parse_args()

    source_files = sorted(args.source_dir.rglob("*.cs")) if args.source_dir.is_dir() else []
    references = []
    for path in sorted(args.reference_dir.glob("*.dll")) if args.reference_dir.is_dir() else []:
        stem = path.stem.lower()
        if stem == "assembly-csharp" or stem in EXCLUDED_FRAMEWORK_ASSEMBLIES:
            continue
        references.append(path)

    report = {
        "schema_version": 1,
        "target_framework": "net472",
        "language_version": "7.3",
        "source_directory": str(args.source_dir),
        "reference_directory": str(args.reference_dir),
        "source_file_count": len(source_files),
        "source_bytes": sum(path.stat().st_size for path in source_files),
        "reference_assembly_count": len(references),
        "excluded_framework_reference_names": sorted(EXCLUDED_FRAMEWORK_ASSEMBLIES),
        "project_file": None,
        "build_exit_code": None,
        "compiler_error_count": None,
        "compiler_warning_count": None,
        "compiler_errors": [],
        "compiler_warnings": [],
        "unity_editor_compile_passed": False,
        "original_game_behavior_verified": False,
    }

    if not source_files:
        report["fatal"] = "No recovered C# source files were found."
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 2

    if not references:
        report["fatal"] = "No recovered non-framework reference assemblies were found."
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 3

    args.work_dir.mkdir(parents=True, exist_ok=True)
    project_path = args.work_dir / "RecoveredAssemblyCSharp.CompileCheck.csproj"
    log_path = args.work_dir / "dotnet-build.log"
    output_path = args.work_dir / "compile-result.json"

    project = [
        '<Project Sdk="Microsoft.NET.Sdk">',
        "  <PropertyGroup>",
        "    <TargetFramework>net472</TargetFramework>",
        "    <LangVersion>7.3</LangVersion>",
        "    <Nullable>disable</Nullable>",
        "    <AllowUnsafeBlocks>true</AllowUnsafeBlocks>",
        "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
        "    <GenerateAssemblyInfo>false</GenerateAssemblyInfo>",
        "    <GenerateTargetFrameworkAttribute>false</GenerateTargetFrameworkAttribute>",
        "    <NoWarn>$(NoWarn);CS1701;CS1702;CS0436;CS0618</NoWarn>",
        "    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>",
        "    <OutputType>Library</OutputType>",
        "  </PropertyGroup>",
        "  <ItemGroup>",
        '    <PackageReference Include="Microsoft.NETFramework.ReferenceAssemblies.net472" Version="1.0.3" PrivateAssets="All" />',
        "  </ItemGroup>",
        "  <ItemGroup>",
    ]
    for source in source_files:
        project.append(
            f'    <Compile Include="{xml_escape(str(source.resolve()))}" />'
        )
    project.append("  </ItemGroup>")
    project.append("  <ItemGroup>")
    for reference in references:
        project.append(
            f'    <Reference Include="{xml_escape(reference.stem)}">'
            f'<HintPath>{xml_escape(str(reference.resolve()))}</HintPath>'
            "</Reference>"
        )
    project.extend(["  </ItemGroup>", "</Project>", ""])
    project_path.write_text("\n".join(project), encoding="utf-8")

    report["project_file"] = str(project_path)
    command = [
        "dotnet",
        "build",
        str(project_path),
        "--configuration",
        args.configuration,
        "--nologo",
        "--verbosity",
        "minimal",
    ]
    process = subprocess.run(
        command,
        cwd=args.work_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    log_path.write_text(process.stdout, encoding="utf-8")
    report["build_exit_code"] = process.returncode
    report["build_log"] = str(log_path)

    errors = []
    warnings = []
    for line in process.stdout.splitlines():
        if re.search(r"\berror\s+[A-Z]{1,4}\d{3,5}\s*:", line, re.I):
            errors.append(line.strip())
        elif re.search(r"\bwarning\s+[A-Z]{1,4}\d{3,5}\s*:", line, re.I):
            warnings.append(line.strip())

    report["compiler_error_count"] = len(errors)
    report["compiler_warning_count"] = len(warnings)
    report["compiler_errors"] = errors[:500]
    report["compiler_warnings"] = warnings[:200]
    report["source_compile_passed"] = process.returncode == 0

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    output_path.write_text(json.dumps({
        "exit_code": process.returncode,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "log_path": str(log_path),
    }, indent=2), encoding="utf-8")

    print(json.dumps({
        "target_framework": report["target_framework"],
        "language_version": report["language_version"],
        "source_file_count": report["source_file_count"],
        "reference_assembly_count": report["reference_assembly_count"],
        "build_exit_code": report["build_exit_code"],
        "compiler_error_count": report["compiler_error_count"],
        "compiler_warning_count": report["compiler_warning_count"],
        "source_compile_passed": report["source_compile_passed"],
        "unity_editor_compile_passed": False,
        "original_game_behavior_verified": False,
        "report": str(args.report),
    }, indent=2))
    return 0 if process.returncode == 0 else 4


if __name__ == "__main__":
    raise SystemExit(main())
