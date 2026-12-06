"""Porovnání řeči Orcy s textem stránky (ctecka/rec.py) a vyhodnocení kroků."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka.rec import LogOrcy, norm, obsahuje

RADKY = [
    "00:20:14.792738 - SPEECH OUTPUT: 'Další' {'established': False}",
    "00:20:14.793347 - SPEECH OUTPUT: 'button.' {'established': False}",
    "00:20:14.793400 - FOCUS MANAGER: Locus of focus is [button: 'Další']",
    "00:20:14.793500 - SPEECH OUTPUT: 'button.' {'established': False}",
]


class Normalizace(unittest.TestCase):
    def test_interpunkce_a_velikost_pismen(self) -> None:
        self.assertEqual(norm("Schody S030, 3 z 111"), "schody s030 3 z 111")
        self.assertEqual(norm("  BRÁNY,\tbranky "), "brány branky")

    def test_diakritika_zustava(self) -> None:
        # „Zavřít“ a „Zavrit“ nejsou totéž: čtečka by vyslovila jiné slovo.
        self.assertNotEqual(norm("Zavřít"), norm("Zavrit"))


class Shoda(unittest.TestCase):
    def test_cely_text_v_jedne_promluve(self) -> None:
        self.assertTrue(obsahuje("Schody S030, 3 z 111", ["Schody S030, 3 z 111"]))

    def test_text_rozdeleny_do_promluv(self) -> None:
        self.assertTrue(
            obsahuje("Zvětšit: Křídlová brána", ["Zvětšit:", "Křídlová brána", "button."])
        )

    def test_cast_textu_nestaci(self) -> None:
        # Dřív (mordecAI) stačilo prvních 40 znaků kdekoli v celé řeči.
        self.assertFalse(obsahuje("Schody S030, 3 z 111", ["Schody S030"]))
        self.assertFalse(obsahuje("Další", ["Předchozí", "button."]))

    def test_jen_cela_slova(self) -> None:
        self.assertFalse(obsahuje("Zavřít", ["Nezavřít"]))
        self.assertFalse(obsahuje("3 z 11", ["Schody, 3 z 111"]))

    def test_ticho_a_prazdny_text(self) -> None:
        self.assertFalse(obsahuje("Zavřít", []))
        self.assertFalse(obsahuje("", ["cokoli"]))


class Log(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.cesta = pathlib.Path(self.tmp.name) / "orca.log"
        self.log = LogOrcy(self.cesta)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_chybejici_log(self) -> None:
        self.assertEqual(self.log.delka(), 0)
        self.assertEqual(self.log.vyslovene(), [])

    def test_rec_bez_opakovani_za_sebou(self) -> None:
        self.cesta.write_text("\n".join(RADKY) + "\n", encoding="utf-8")
        self.assertEqual(self.log.vyslovene(), ["Další", "button."])

    def test_rec_kroku_je_jen_to_co_pribylo(self) -> None:
        self.cesta.write_text(RADKY[0] + "\n", encoding="utf-8")
        od = self.log.delka()
        with self.cesta.open("a", encoding="utf-8") as soubor:
            soubor.write(
                "00:20:20.0 - SPEECH OUTPUT: 'Schody S030, 3 z 111' {'established': False}\n"
            )
        self.assertEqual(self.log.vyslovene(od), ["Schody S030, 3 z 111"])
        self.assertEqual(
            self.log.pockej_na_ticho(od, ticho_s=0.2, nejdele_s=2), ["Schody S030, 3 z 111"]
        )

    def test_ticho_vrati_prazdnou_rec(self) -> None:
        self.cesta.write_text(RADKY[0] + "\n", encoding="utf-8")
        self.assertEqual(self.log.pockej_na_ticho(self.log.delka(), ticho_s=0.1, nejdele_s=0.5), [])


if __name__ == "__main__":
    unittest.main()
