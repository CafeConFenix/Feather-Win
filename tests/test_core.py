import tempfile
import unittest
from pathlib import Path

from featherwin import core


class CoreTests(unittest.TestCase):
    def test_size_counts_a_single_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(b"feather")
            self.assertEqual(core._size(str(path)), 7)

    def test_size_counts_nested_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.bin").write_bytes(b"123")
            nested = root / "nested"
            nested.mkdir()
            (nested / "two.bin").write_bytes(b"45678")
            self.assertEqual(core._size(str(root)), 8)

    def test_size_of_missing_path_is_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(core._size(str(Path(tmp) / "missing")), 0)

    def test_tweak_metadata_keeps_risk_and_translations(self):
        tweak = core.T("sample", "privacy", 2, "Example", "Ejemplo")
        self.assertEqual(tweak["id"], "sample")
        self.assertEqual(tweak["risk"], 2)
        self.assertEqual(tweak["name"], ("Example", "Ejemplo"))
        self.assertEqual(tweak["regs"], [])
        self.assertEqual(tweak["tasks"], [])


if __name__ == "__main__":
    unittest.main()
