#!/usr/bin/env python3
"""Deterministic regression tests for metadata-identity recovery sharding."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("build_recovery_shards.py")
SPEC = importlib.util.spec_from_file_location("build_recovery_shards", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT}")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

OUTER = "Game.Outer" + chr(96) + "1"
NESTED = OUTER + "+Nested" + chr(96) + "1"


class RecoveryShardBuilderTests(unittest.TestCase):
    def test_json_diagnostics_preserve_pipe_names_and_declaring_root_grouping(self) -> None:
        records = [
            {
                "FullName": OUTER,
                "DisplayFullName": "Game.Outer<T>",
                "RootFullName": OUTER,
                "Assembly": "Assembly-CSharp",
                "MetadataToken": "0x02000001",
            },
            {
                "FullName": NESTED,
                "DisplayFullName": "Game.Outer<T>+Nested<U>",
                "RootFullName": OUTER,
                "Assembly": "Assembly-CSharp",
                "MetadataToken": "0x02000002",
            },
            {
                "FullName": "Game.Pipe|Name",
                "DisplayFullName": "Game.Pipe|Name",
                "RootFullName": "Game.Pipe|Name",
                "Assembly": "Assembly-CSharp",
                "MetadataToken": "0x02000003",
            },
            {
                "FullName": "Game.Duplicate",
                "DisplayFullName": "Game.Duplicate",
                "RootFullName": "Game.Duplicate",
                "Assembly": "Assembly-CSharp",
                "MetadataToken": "0x02000004",
            },
            {
                "FullName": "Game.Duplicate",
                "DisplayFullName": "Game.Duplicate",
                "RootFullName": "Game.Duplicate",
                "Assembly": "Assembly-CSharp",
                "MetadataToken": "0x02000005",
            },
        ]

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "types.txt"
            output = root / "shards"
            lines = []
            for record in records:
                lines.append("TYPE_SELECTOR: " + record["FullName"])
                lines.append("TYPE_DIAGNOSTIC_JSON: " + json.dumps(record, separators=(",", ":")))
            source.write_text("\n".join(lines) + "\n", encoding="utf-8")

            with patch("sys.argv", [
                "build_recovery_shards.py",
                "--types-file", str(source),
                "--output", str(output),
                "--shards", "4",
            ]):
                self.assertEqual(MODULE.main(), 0)

            manifest = json.loads((output / "shard-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["total_type_count"], 4)
            self.assertEqual(manifest["raw_type_definition_count"], 5)
            self.assertEqual(manifest["diagnostic_record_count"], 5)
            self.assertEqual(manifest["diagnostic_missing_count"], 0)
            self.assertEqual(manifest["diagnostic_extra_count"], 0)
            self.assertEqual(manifest["same_assembly_duplicate_type_name_count"], 1)
            self.assertEqual(manifest["root_type_mapping"][NESTED], OUTER)
            self.assertEqual(
                MODULE.bucket_for(OUTER, 4, manifest["root_type_mapping"]),
                MODULE.bucket_for(NESTED, 4, manifest["root_type_mapping"]),
            )
            selectors = []
            for shard in manifest["shards"]:
                selectors.extend(
                    line.strip()
                    for line in (output / shard["file"]).read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.startswith("#")
                )
            self.assertIn("Game.Pipe|Name", selectors)
            self.assertEqual(len(selectors), 4)

    def test_missing_diagnostics_are_counted_and_not_silently_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "types.txt"
            source.write_text("TYPE_SELECTOR: Game.WithoutDiagnostic\n", encoding="utf-8")
            names, duplicates, raw_count, diag_count, missing, extra, same_assembly, roots = (
                MODULE.read_types(source)
            )
            self.assertEqual(names, ["Game.WithoutDiagnostic"])
            self.assertEqual(raw_count, 1)
            self.assertEqual(diag_count, 0)
            self.assertEqual(missing, 1)
            self.assertEqual(extra, 0)
            self.assertEqual(same_assembly, 0)
            self.assertEqual(roots, {})

    def test_same_full_name_in_two_assemblies_is_not_a_same_assembly_collision(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "types.txt"
            records = [
                {
                    "FullName": "Shared.Config",
                    "DisplayFullName": "Shared.Config",
                    "RootFullName": "Shared.Config",
                    "Assembly": "Assembly-CSharp",
                    "MetadataToken": "0x02000001",
                },
                {
                    "FullName": "Shared.Config",
                    "DisplayFullName": "Shared.Config",
                    "RootFullName": "Shared.Config",
                    "Assembly": "OtherAssembly",
                    "MetadataToken": "0x02000002",
                },
            ]
            body = []
            for item in records:
                body.append("TYPE_SELECTOR: " + item["FullName"])
                body.append("TYPE_DIAGNOSTIC_JSON: " + json.dumps(item))
            source.write_text("\n".join(body) + "\n", encoding="utf-8")

            names, duplicates, raw_count, diag_count, missing, extra, same_assembly, roots = (
                MODULE.read_types(source)
            )
            self.assertEqual(names, ["Shared.Config"])
            self.assertEqual(len(duplicates), 1)
            self.assertEqual(duplicates[0]["assembly_names"], ["Assembly-CSharp", "OtherAssembly"])
            self.assertFalse(duplicates[0]["duplicate_within_same_assembly"])
            self.assertEqual(same_assembly, 0)
            self.assertEqual(missing, 0)
            self.assertEqual(extra, 0)


if __name__ == "__main__":
    unittest.main()
