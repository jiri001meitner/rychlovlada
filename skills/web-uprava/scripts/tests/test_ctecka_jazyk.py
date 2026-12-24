"""Jazyk testu se čtečkou podle `lang` stránky (ctecka/jazyk) a hlas promluv (ctecka/rec)."""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka import jazyk
from ctecka.rec import LogOrcy, chyba_hlasu


class Locale(unittest.TestCase):
    def test_jazyk_stranky_urci_locale(self) -> None:
        for lang, cekano in {"en": "en_US", "cs": "cs_CZ", "de": "de_DE", "uk": "uk_UA",
                             "pt-BR": "pt_BR", "en-gb": "en_GB"}.items():
            self.assertEqual(jazyk.nazev_locale(lang), cekano)

    def test_neznamy_jazyk_je_chyba(self) -> None:
        with self.assertRaises(jazyk.NeznamyJazyk):
            jazyk.nazev_locale("qqx")

    def test_locale_funguje_i_kdyz_v_systemu_neni(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
            env = jazyk.prostredi("vi")
            self.assertEqual((env["LC_ALL"], env["LANGUAGE"]), ("vi_VN.UTF-8", "vi_VN"))
            hotovo = subprocess.run(
                [sys.executable, "-c", "import locale; print(locale.setlocale(locale.LC_ALL, ''))"],
                env={**os.environ, **env}, capture_output=True, text=True, check=True)
        self.assertEqual(hotovo.stdout.strip(), "vi_VN.UTF-8")


class Stranky(unittest.TestCase):
    def test_kazdy_jazyk_ma_vlastni_orcu(self) -> None:
        a, b, c = ({"adresa": x} for x in ("/", "/kontakt/", "/en/"))
        self.assertEqual(jazyk.skupiny([a, b, c], ["cs", "cs", "en"]), [("cs", [a, b]), ("en", [c])])

    def test_vady_lang(self) -> None:
        self.assertIn("nemá", jazyk.chyba_jazyka("", None) or "")
        self.assertIn("očekává", jazyk.chyba_jazyka("en", "cs_CZ.UTF-8") or "")
        self.assertIsNone(jazyk.chyba_jazyka("pt-BR", "pt"))
        self.assertIsNone(jazyk.chyba_jazyka("cs", None))


class Hlas(unittest.TestCase):
    hlasy = [("Main navigation", "cs-cz"), ("Log in", "en"), ("button", "en-us")]

    def test_spravny_hlas(self) -> None:
        self.assertIsNone(chyba_hlasu("Log in", {"en"}, self.hlasy))

    def test_cizi_hlas_je_chyba(self) -> None:
        self.assertIn("cs-cz", chyba_hlasu("Main navigation", {"en"}, self.hlasy) or "")

    def test_nezjisteny_hlas_neprojde_potichu(self) -> None:
        self.assertIn("nejde zjistit", chyba_hlasu("Settings", {"en"}, self.hlasy) or "")

    def test_hlas_z_logu(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cesta = pathlib.Path(tmp) / "orca.log"
            cesta.write_text(
                "12:06:23.5 - SPEECH OUTPUT: 'Username'{'established': 'False',\n"
                "                   'voice-type': 'default'}\n"
                "12:06:23.6 - SPEECH DISPATCHER: Speaking 'Username' as string\n"
                "                  ORCA rate 50, volume 10.0, language en, punctuation: MOST\n"
                "                  SD rate 0, pitch 0, volume 100, language en\n",
                encoding="utf-8",
            )
            self.assertEqual(LogOrcy(cesta).hlasy(), [("Username", "en")])


if __name__ == "__main__":
    unittest.main()
