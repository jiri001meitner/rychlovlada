"""Stálá poloha záhlaví (kontrola_zahlavi.py): při přechodu mezi stránkami neuskočí."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_zahlavi import porovnej


def stranka(url: str, x: float = 100, jazyk: str = "cs", hlava: bool = True, **dalsi: list[float]) -> tuple[str, dict]:
    """Stránka se záhlavím na dané poloze."""
    return url, {"jazyk": jazyk, "hlava": hlava, "mista": {"záhlaví": [x, 0, 800], **dalsi}}


class ZahlaviTest(unittest.TestCase):
    """Porovnání polohy mezi stránkami."""

    def test_stejna_poloha(self) -> None:
        self.assertEqual(porovnej([stranka("/"), stranka("/a/", 100.6)]), [])

    def test_posun(self) -> None:
        nalezy = porovnej([stranka("/"), stranka("/a/", 20)])
        self.assertEqual(len(nalezy), 1)
        self.assertIn("/a/ proti /: záhlaví", nalezy[0])

    def test_jina_sirka_odkazu(self) -> None:
        self.assertEqual(len(porovnej([stranka("/", odkaz=[1, 2, 50]), stranka("/a/", odkaz=[1, 2, 80])])), 1)

    def test_odkaz_jen_na_jedne_strance(self) -> None:
        self.assertEqual(porovnej([stranka("/", odkaz=[1, 2, 50]), stranka("/a/")]), [])

    def test_jazyky_zvlast(self) -> None:
        self.assertEqual(porovnej([stranka("/"), stranka("/en/", 20, "en")]), [])

    def test_stranka_bez_zahlavi(self) -> None:
        self.assertEqual(porovnej([stranka("/"), stranka("/tisk/", 0, hlava=False)]), [])


if __name__ == "__main__":
    unittest.main()
