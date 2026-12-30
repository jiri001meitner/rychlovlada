"""Testy pro `externi_odkazy.py`."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "externi_odkazy.py"
HLAVA = '<html lang="{}"><head><link rel="canonical" href="https://www.a.cz/"></head><body>'


def spust(telo: str, *volby: str, jazyk: str = "cs") -> tuple[int, str, str]:
    """Kód, výpis a stránka po běhu nástroje."""
    with tempfile.TemporaryDirectory() as tmp:
        stranka = Path(tmp, "index.html")
        stranka.write_text(f"{HLAVA.format(jazyk)}{telo}</body></html>", encoding="utf-8")
        beh = subprocess.run(
            [sys.executable, "-I", str(SKRIPT), tmp, *volby],
            capture_output=True,
            text=True,
            check=False,
        )
        return beh.returncode, beh.stdout + beh.stderr, stranka.read_text(encoding="utf-8")


class TestExterniOdkazy(unittest.TestCase):
    """Nový panel dostanou jen odkazy na jiné weby."""

    def test_externi(self) -> None:
        """Zachová `rel` i popis a dostane jeden skrytý popis na stránku."""
        odkaz = '<a href="https://b.cz/?a=1&amp;b=2" rel="nofollow" aria-describedby="x">b</a>'
        _, _, web = spust(odkaz * 2)
        self.assertEqual(web.count('target="_blank"'), 2)
        self.assertIn('rel="nofollow noopener"', web)
        self.assertIn('aria-describedby="x novy-panel"', web)
        self.assertIn('href="https://b.cz/?a=1&amp;b=2"', web)
        self.assertEqual(web.count('id="novy-panel" hidden>Otevře se v novém panelu<'), 1)

    def test_ostatni_beze_zmeny(self) -> None:
        """Vlastní web, kotvy, telefon, e-mail a skripty se nemění."""
        for telo in (
            '<a href="/x/">x</a><a href="#y">y</a>',
            '<a href="https://a.cz/x/">x</a>',
            '<a href="tel:+420123">t</a><a href="mailto:x@b.cz">m</a>',
            """<script>let s = '<a href="https://b.cz/">b</a>';</script>""",
        ):
            with self.subTest(telo=telo):
                self.assertIn(telo, spust(telo)[2])
                self.assertNotIn("novy-panel", spust(telo)[2])

    def test_jazyk(self) -> None:
        """Popis je v jazyce stránky."""
        web = spust('<a href="https://b.cz/">b</a>', jazyk="en-GB")[2]
        self.assertIn("Opens in a new tab", web)

    def test_kontrola(self) -> None:
        """Kontrola najde odkaz bez nového panelu a stránku nemění."""
        kod, vystup, web = spust('<a href="https://b.cz/">b</a>', "--kontrola")
        self.assertEqual(kod, 1)
        self.assertIn("https://b.cz/", vystup)
        self.assertNotIn("_blank", web)
        self.assertEqual(spust('<a target=_blank href="//b.cz/">b</a>', "--kontrola")[0], 0)


if __name__ == "__main__":
    unittest.main()
