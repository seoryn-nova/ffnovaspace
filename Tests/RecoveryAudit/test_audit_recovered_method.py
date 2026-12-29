import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "RecoveryAudit"))

from audit_recovered_method import audit, extract_method_bodies, find_type_files


class NestedRecoveredMethodTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "COW.COWGameEntry.decompiled.cs"
        self.source_file.write_text(
            """using System;

namespace COW
{
    public class COWGameEntry
    {
        private sealed class <EnterFrontEndGame>c__AnonStorey0
        {
            public <EnterFrontEndGame>c__AnonStorey0()
            {
                scene = default;
            }

            internal void <>m__0()
            {
                SceneManager.LoadScene(scene);
            }
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_nested_il2cpp_type_resolves_to_csharp_local_name(self):
        files = find_type_files(
            self.source_dir,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0",
        )
        self.assertEqual([self.source_file], files)

    def test_compiler_generated_callback_name_is_extractable(self):
        source = self.source_file.read_text(encoding="utf-8")
        matches = extract_method_bodies(source, "<>m__0")
        self.assertEqual(1, len(matches))
        self.assertIn("internal void <>m__0()", matches[0][0])
        self.assertIn("SceneManager.LoadScene(scene)", matches[0][1])

    def test_nested_method_audit_finds_the_exact_callback(self):
        report = audit(
            self.source_dir,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0::<>m__0",
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"])
        self.assertEqual(1, report["method_match_count"])

    def test_nested_constructor_name_is_extractable(self):
        source = self.source_file.read_text(encoding="utf-8")
        matches = extract_method_bodies(source, "<EnterFrontEndGame>c__AnonStorey0")
        self.assertEqual(1, len(matches))
        self.assertIn("public <EnterFrontEndGame>c__AnonStorey0()", matches[0][0])



class OverloadSignatureSelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.ResourceManager.decompiled.cs"
        self.source_file.write_text(
            """namespace GCommon
{
    public class ResourceManager
    {
        public unsafe bool Init(bool useAssetBundle, string[] dontDestoryResources = null)
        {
            return true;
        }

        private void Init(string path, int option)
        {
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_signature_filter_selects_the_requested_overload(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::Init",
            "bool Init(bool useAssetBundle, string[] dontDestoryResources = null)",
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual(2, report["candidate_method_match_count"])
        self.assertIn("bool Init(bool useAssetBundle", report["methods"][0]["signature"])

    def test_signature_filter_does_not_hide_missing_method(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::MissingMethod",
            "MissingMethod(bool useAssetBundle)",
        )
        self.assertEqual("NO_SOURCE", report["quality"])
        self.assertEqual(0, report["method_match_count"])

    def test_signature_filter_reports_no_match_instead_of_ambiguous_pass(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::Init",
            "Init(float missing)",
        )
        self.assertEqual("NO_SIGNATURE_MATCH", report["quality"])
        self.assertEqual(0, report["method_match_count"])
        self.assertEqual(2, report["candidate_method_match_count"])
        self.assertEqual(2, len(report["candidate_signatures"]))


class ConstructorNameMappingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.UIBaseScene.decompiled.cs"
        self.source_file.write_text(
            """namespace GCommon
{
    public class UIBaseScene
    {
        public unsafe UIBaseScene()
        {
            m_RootControllers = new System.Collections.Generic.List<UIBaseController>();
        }

        static UIBaseScene()
        {
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_instance_constructor_selector_maps_to_csharp_constructor_name(self):
        report = audit(self.source_dir, "GCommon.UIBaseScene::.ctor")
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"], repr(report))
        self.assertIn("UIBaseScene()", report["methods"][0]["signature"])

    def test_static_constructor_selector_maps_to_csharp_type_initializer(self):
        report = audit(self.source_dir, "GCommon.UIBaseScene::.cctor")
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"], repr(report))
        self.assertIn("static UIBaseScene()", report["methods"][0]["signature"])


if __name__ == "__main__":
    unittest.main()
