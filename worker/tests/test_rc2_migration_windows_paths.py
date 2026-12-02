"""Regression coverage for Windows-equivalent RC2 migration paths."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vrs_rc2_migration import layout


class WindowsMigrationPaths(unittest.TestCase):
    def inventory(self, *names, dirs=()):
        return {"files": {n: {"bytes": 1} for n in names}, "dirs": list(dirs)}

    def test_generated_state_excluded(self):
        inv = self.inventory("old.py", "RUNTIME/python.exe", "CONFIG/Portable.JSON",
                             "Config/Install-CPU.json", "Cache/Downloads/a", "workspace/keep",
                             dirs=("RUNTIME", "Cache/Downloads", "workspace"))
        subset, counts = layout(inv, ["old.py"], ["new.py"], "cpu")
        self.assertEqual(set(subset["files"]), {"workspace/keep"})
        self.assertEqual(subset["dirs"], ["workspace"])
        self.assertEqual(counts["omitted_generated_files"], 4)

    def test_other_install_plan_rejected(self):
        with self.assertRaisesRegex(ValueError, "multiple install plans"):
            layout(self.inventory("CONFIG/INSTALL-CUDA.JSON"), [], [], "cpu")

    def test_transaction_rejected(self):
        for name in ("Workspace/Source-Update/JOURNAL.JSON",
                     "WORKSPACE/source-update/RC2-Receipt.json"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "transaction"):
                layout(self.inventory(name), [], [], "cpu")

    def test_managed_generated_path_rejected(self):
        for name in ("Runtime/a", "CONFIG/PORTABLE.JSON", "Cache/Downloads/a"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "generated state"):
                layout(self.inventory(), [], [name], "cpu")

    def test_retained_collision_rejected(self):
        for name in ("WORKSPACE/KEEP", "workspace/keep/child"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "collides"):
                layout(self.inventory("workspace/keep"), [], [name], "cpu")


if __name__ == "__main__":
    unittest.main()
