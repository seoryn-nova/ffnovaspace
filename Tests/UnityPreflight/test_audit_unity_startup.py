import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "UnityPreflight"))

from audit_unity_startup import audit_project


class UnityStartupPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for folder in (
            "Assets/Scenes",
            "Assets/Scripts/COW",
            "Assets/Scripts/GCommon",
            "ProjectSettings",
        ):
            (self.root / folder).mkdir(parents=True, exist_ok=True)

        self.startup_guid = "116630f170bcf5945a525dd27b8e4221"
        (self.root / "Assets/Scripts/COW/GameStartup.cs").write_text(
            "namespace COW { public class GameStartup {} }\n", encoding="utf-8"
        )
        (self.root / "Assets/Scripts/COW/GameStartup.cs.meta").write_text(
            "fileFormatVersion: 2\nguid: " + self.startup_guid + "\n", encoding="utf-8"
        )

        for path in (
            "Assets/Scripts/COW/COWGameEntry.cs",
            "Assets/Scripts/COW/COWGameBase.cs",
            "Assets/Scripts/COW/UILauncherController.cs",
            "Assets/Scripts/GCommon/UIBaseController.cs",
            "Assets/Scripts/GCommon/UIBaseScene.cs",
        ):
            (self.root / path).write_text("// fixture\n", encoding="utf-8")

        (self.root / "Assets/Scenes/Launcher.unity").write_text(
            """%YAML 1.1
--- !u!1 &8
GameObject:
  m_Component:
  - component: {fileID: 33}
  - component: {fileID: 34}
  m_Name: GameStartup
--- !u!114 &33
MonoBehaviour:
  m_GameObject: {fileID: 8}
  m_Enabled: 1
  m_Script: {fileID: 11500000, guid: 116630f170bcf5945a525dd27b8e4221, type: 3}
--- !u!114 &34
MonoBehaviour:
  m_GameObject: {fileID: 8}
  m_Enabled: 0
  m_Script: {fileID: 11500000, guid: 116630f170bcf5945a525dd27b8e4221, type: 3}
""",
            encoding="utf-8",
        )
        (self.root / "Assets/Scenes/Launcher.unity.meta").write_text(
            "fileFormatVersion: 2\nguid: bab918f70e5aeb64cbc729031167405e\n",
            encoding="utf-8",
        )
        (self.root / "ProjectSettings/ProjectVersion.txt").write_text(
            "m_EditorVersion: 2018.4.11f1\n", encoding="utf-8"
        )
        (self.root / "ProjectSettings/EditorBuildSettings.asset").write_text(
            """m_Scenes:
  - enabled: 1
    path: Assets/Scenes/Launcher.unity
    guid: bab918f70e5aeb64cbc729031167405e
""",
            encoding="utf-8",
        )
        (self.root / "Assembly-CSharp.csproj").write_text(
            '<Project><ItemGroup><Compile Include="Assets/Scripts/COW/GameStartup.cs" /></ItemGroup></Project>',
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_launcher_with_one_active_startup_passes(self):
        report = audit_project(self.root)
        self.assertEqual("STATIC_PREFLIGHT_PASS", report["status"])
        self.assertEqual([], report["blockers"])
        startup_components = report["launcher_scene"]["game_startup_components"]
        self.assertEqual(2, len(startup_components))
        self.assertEqual(1, sum(1 for component in startup_components if component["enabled"]))

    def test_duplicate_active_game_startup_is_blocked(self):
        scene = self.root / "Assets/Scenes/Launcher.unity"
        value = scene.read_text(encoding="utf-8").replace(
            "m_Enabled: 0\n  m_Script:",
            "m_Enabled: 1\n  m_Script:",
        )
        scene.write_text(value, encoding="utf-8")
        report = audit_project(self.root)
        self.assertEqual("BLOCKED", report["status"])
        self.assertTrue(any("exactly one enabled" in row for row in report["blockers"]))

    def test_missing_startup_source_is_reported(self):
        (self.root / "Assets/Scripts/COW/COWGameEntry.cs").unlink()
        report = audit_project(self.root)
        self.assertEqual("BLOCKED", report["status"])
        self.assertIn("Assets/Scripts/COW/COWGameEntry.cs",
                      report["missing_required_startup_sources"])

    def test_launcher_scene_guid_mismatch_is_blocked(self):
        build = self.root / "ProjectSettings/EditorBuildSettings.asset"
        build.write_text(build.read_text(encoding="utf-8").replace(
            "bab918f70e5aeb64cbc729031167405e",
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        ), encoding="utf-8")
        report = audit_project(self.root)
        self.assertEqual("BLOCKED", report["status"])
        self.assertTrue(any("GUID does not match" in row for row in report["blockers"]))


if __name__ == "__main__":
    unittest.main()
