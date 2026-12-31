"""Písma webu (kontrola_pisem.py): každý text má písmo ze souboru webu, systémové je jen záloha."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_pisem import evaluate


def stav(prvni: str, vykresleno: str, vlastni: bool, rodina: str = "Archivo") -> dict:
    """Naměřená stránka s jedním odstavcem a jedním písmem v @font-face."""
    pouzite = [{"name": vykresleno, "custom": vlastni, "glyphs": 4}]
    return {
        "faces": [{"family": rodina, "status": "loaded"}],
        "elements": [{"first": prvni, "tag": "p", "text": "Text", "used": pouzite}],
        "clipped": [],
        "hscroll": 0,
    }


def nalezy(mereni: dict, *urcena: str) -> list[str]:
    """Nálezy při stejném stavu s písmy i bez nich."""
    return evaluate("/", mereni, mereni, [], set(urcena))


class PismaTest(unittest.TestCase):
    """Vyhodnocení naměřených písem."""

    def test_pismo_ze_souboru(self) -> None:
        self.assertEqual(nalezy(stav("archivo", "Archivo", True), "archivo"), [])

    def test_systemove_pismo_je_chyba(self) -> None:
        for prvni in ("system-ui", "ui-monospace", "monospace", "arial"):
            for urcena in ((), ("archivo",)):
                with self.subTest(prvni=prvni, urcena=urcena):
                    vystup = nalezy(stav(prvni, "Liberation Sans", False), *urcena)
                    self.assertTrue(any(f"„{prvni}“ nemá soubor na webu" in n for n in vystup), vystup)

    def test_font_face_jen_ze_zarizeni(self) -> None:
        """@font-face se samotným local() soubor webu nenahradí."""
        vystup = nalezy(stav("zaloha", "Liberation Sans", False, "zaloha"))
        self.assertTrue(any("nevykreslilo" in n for n in vystup), vystup)

    def test_emoji_neni_nalez(self) -> None:
        self.assertEqual(nalezy(stav("system-ui", "Noto Color Emoji", False)), [])


if __name__ == "__main__":
    unittest.main()
