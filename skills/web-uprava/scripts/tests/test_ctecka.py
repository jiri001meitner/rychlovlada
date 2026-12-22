"""Porovnání řeči Orcy s textem stránky (ctecka/rec.py) a vyhodnocení kroků."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka.rec import LogOrcy, norm, obsahuje
from kontrola_ctecky import _kontext_volby

RADKY = [
    "00:20:14.792738 - SPEECH OUTPUT: 'Další' {'established': False}",
    "00:20:14.793347 - SPEECH OUTPUT: 'button.' {'established': False}",
    "00:20:14.793400 - FOCUS MANAGER: Locus of focus is [button: 'Další']",
    "00:20:14.793500 - SPEECH OUTPUT: 'button.' {'established': False}",
]


class FormatLogu(unittest.TestCase):
    def test_orca_52_bez_mezery_pred_hlasem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cesta = pathlib.Path(tmp) / "orca.log"
            cesta.write_text(
                "11:03:43.534091 - SPEECH OUTPUT: 'Čtečka zapnuta.'{'established': 'False'}\n"
                "11:03:43.534200 - SPEECH OUTPUT: 'button.' {'established': False}\n"
                "11:03:45.220289 - SPEECH OUTPUT: 'SKIP TO MAIN CONTENT'{'established': 'False',\n"
                " 'family': \"{'dialect': '', 'lang': 'en'}\",\n"
                " 'voice-type': 'hyperlink'}\n",
                encoding="utf-8",
            )
            self.assertEqual(LogOrcy(cesta).vyslovene(), ["Čtečka zapnuta.", "button.", "SKIP TO MAIN CONTENT"])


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

    def test_hlaseni_po_pauze_se_pocka(self) -> None:
        """Živá oblast promluví až po pauze za ohlášením tlačítka (tichu kroku)."""
        self.cesta.write_text(RADKY[0] + "\n", encoding="utf-8")
        od = self.log.delka()

        def pozde() -> None:
            time.sleep(0.5)
            with self.cesta.open("a", encoding="utf-8") as soubor:
                soubor.write("00:20:21.0 - SPEECH OUTPUT: 'Copied 55001'\n")

        vlakno = threading.Thread(target=pozde)
        vlakno.start()
        rec = self.log.pockej_na_texty(od, ["Copied 55001"], nejdele_s=3)
        vlakno.join()
        self.assertEqual(rec, ["Copied 55001"])
        self.assertEqual(self.log.pockej_na_texty(od, ["Nikdy"], nejdele_s=0.3), ["Copied 55001"])

    def test_ticho_vrati_prazdnou_rec(self) -> None:
        self.cesta.write_text(RADKY[0] + "\n", encoding="utf-8")
        self.assertEqual(self.log.pockej_na_ticho(self.log.delka(), ticho_s=0.1, nejdele_s=0.5), [])


class KontextVolby(unittest.TestCase):
    def test_vychozi_bez_prihlaseni(self) -> None:
        self.assertEqual(_kontext_volby(1280, 800), {"viewport": {"width": 1280, "height": 800}})

    def test_storage_state_a_hlavicky(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hdr = pathlib.Path(tmp) / "headers.json"
            hdr.write_text(json.dumps({"Authorization": "Basic dGVzdA=="}), encoding="utf-8")
            stav = str(pathlib.Path(tmp) / "state.json")
            volby = _kontext_volby(1440, 900, storage_state=stav, headers_file=str(hdr))
        self.assertEqual(volby["viewport"], {"width": 1440, "height": 900})
        self.assertEqual(volby["storage_state"], stav)
        self.assertEqual(volby["extra_http_headers"], {"Authorization": "Basic dGVzdA=="})


if __name__ == "__main__":
    unittest.main()
