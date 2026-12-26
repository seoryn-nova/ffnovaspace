import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "RecoveryAudit"))

from audit_trivial_nested_constructor import audit


class TrivialNestedConstructorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.src = self.root / "decompiled"
        self.src.mkdir()
        self.source = self.src / "COW.COWGameEntry.decompiled.cs"
        self.source.write_text(
            """namespace COW
{
    public class COWGameEntry
    {
        private sealed class <EnterFrontEndGame>c__AnonStorey0
        {
            internal UnityEngine.SceneManagement.Scene scene;
            internal void <>m__0()
            {
                SceneManager.UnloadSceneAsync(scene);
            }
        }
    }
}
""",
            encoding="utf-8",
        )
        self.recovery = self.root / "recovery-audit.json"
        self.recovery.write_text(
            json.dumps({
                "Methods": [{
                    "Type": "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0",
                    "Method": "System.Void COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0::.ctor()",
                    "Status": "Generated",
                    "NativePointer": "0x00A184CC",
                    "RawMachineCodeBytes": 8,
                    "IsilInstructionCount": 3,
                    "CilInstructionCount": 1,
                    "NotImplementedInstructionCount": 0,
                    "CilStackAuditFailed": False,
                    "AnalysisWarnings": [],
                }]
            }),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_audit(self):
        return audit(
            self.src, self.recovery,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0",
            "0x00A184CC", 8, 3, 1
        )

    def test_implicit_default_constructor_is_recognized_with_native_proof(self):
        result = self.run_audit()
        self.assertEqual("TRIVIAL_DEFAULT_CONSTRUCTOR", result["quality"])
        self.assertEqual(1, result["file_count"])
        self.assertEqual(1, result["method_match_count"])
        self.assertEqual([], result["blocking_reasons"])

    def test_rejects_wrong_native_method_length(self):
        result = audit(
            self.src, self.recovery,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0",
            "0x00A184CC", 12, 3, 1
        )
        self.assertEqual("BLOCKED", result["quality"])
        self.assertTrue(result["blocking_reasons"])

    def test_rejects_explicit_constructor_body(self):
        self.source.write_text(
            """namespace COW
{
    public class COWGameEntry
    {
        private sealed class <EnterFrontEndGame>c__AnonStorey0
        {
            public <EnterFrontEndGame>c__AnonStorey0()
            {
                scene = default;
            }
        }
    }
}
""",
            encoding="utf-8",
        )
        result = self.run_audit()
        self.assertEqual("BLOCKED", result["quality"])
        self.assertIn(
            "An explicit constructor body exists; this specialized implicit-ctor path must not be used.",
            result["blocking_reasons"],
        )


if __name__ == "__main__":
    unittest.main()
