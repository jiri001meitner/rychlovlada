"""Náhledy snímků obrazovky (nahledy.py)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from nahledy import Image, main


class NahledyTest(unittest.TestCase):
    """Zmenšení širokých snímků, malé beze změny, náhledy se znovu nezmenšují."""

    def test_zmensi_siroke_a_necha_male(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            Image.new("RGB", (2415, 1255)).save(root / "siroky.png")
            Image.new("RGB", (414, 900)).save(root / "mobil.png")
            self.assertEqual(main([str(root)]), 0)
            with Image.open(root / "nahledy" / "siroky.png") as obr:
                self.assertEqual(obr.size, (800, 416))
            with Image.open(root / "nahledy" / "mobil.png") as obr:
                self.assertEqual(obr.size, (414, 900))
            self.assertEqual(
                main([str(root)]), 0
            )  # druhý běh náhledy nebere jako snímky
            self.assertFalse((root / "nahledy" / "nahledy").exists())

    def test_bez_snimku_selze(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([tmp]), 1)


if __name__ == "__main__":
    unittest.main()
