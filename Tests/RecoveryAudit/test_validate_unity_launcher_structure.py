import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "RecoveryAudit"))

from validate_unity_launcher_structure import script_meta_matches_type


class MonoScriptMetadataPathTests(unittest.TestCase):
    def test_matches_linux_style_relative_path(self):
        self.assertTrue(
            script_meta_matches_type(
                "Assets/Scripts/COW/GameStartup.cs.meta",
                "GameStartup",
            )
        )

    def test_matches_windows_style_relative_path(self):
        self.assertTrue(
            script_meta_matches_type(
                r"Assets\Scripts\COW\GameStartup.cs.meta",
                "GameStartup",
            )
        )

    def test_rejects_wrong_class_name(self):
        self.assertFalse(
            script_meta_matches_type(
                "Assets/Scripts/COW/GameStartup.cs.meta",
                "UILauncherController",
            )
        )

    def test_rejects_non_script_metadata(self):
        self.assertFalse(
            script_meta_matches_type(
                "Assets/Scripts/COW/GameStartup.prefab.meta",
                "GameStartup",
            )
        )


if __name__ == "__main__":
    unittest.main()
