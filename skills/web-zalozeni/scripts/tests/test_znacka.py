"""Testy pro `kontrola_znacky.py`."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "kontrola_znacky.py"
ZAKLAD: dict[str, str | None] = {
    "brand/brand-guidelines.md": "# Značka\n",
    "brand/tokens.json": '{"name": "Test"}',
    "brand/logo/symbol.svg": "<svg></svg>",
    "brand/fonts/font.woff2": "data",
    "brand/fonts/OFL.txt": "SIL OFL",
    "src/data/brand.test.ts": "import t from '../../brand/tokens.json';",
}


def spust(zmeny: dict[str, str | None]) -> tuple[int, str]:
    """Pustí kontrolu nad vzorovým projektem se změnami (None = soubor chybí)."""
    with tempfile.TemporaryDirectory() as tmp:
        for jmeno, obsah in {**ZAKLAD, **zmeny}.items():
            if obsah is not None:
                cil = Path(tmp, jmeno)
                cil.parent.mkdir(parents=True, exist_ok=True)
                cil.write_text(obsah, encoding="utf-8")
        beh = subprocess.run(
            [sys.executable, "-I", str(SKRIPT), tmp],
            capture_output=True,
            text=True,
            check=False,
        )
        return beh.returncode, beh.stdout + beh.stderr


class TestZnacka(unittest.TestCase):
    """Každé chybějící jádro značky musí kontrola nahlásit."""

    def test_uplna_znacka_projde(self) -> None:
        """Projekt s úplným jádrem `brand/` a testem projde."""
        kod, vystup = spust({})
        self.assertEqual(kod, 0, vystup)

    def test_podslozky_pisem_a_skript_kontrastu(self) -> None:
        """Písma v podsložkách a `check:contrast` v `package.json` projdou."""
        zmeny: dict[str, str | None] = {
            "brand/fonts/font.woff2": None,
            "brand/fonts/OFL.txt": None,
            "brand/fonts/rodina/font.ttf": "data",
            "brand/fonts/rodina/LICENSE.txt": "OFL",
            "src/data/brand.test.ts": None,
            "package.json": '{"scripts": {"check:contrast": "python3 x.py"}}',
        }
        kod, vystup = spust(zmeny)
        self.assertEqual(kod, 0, vystup)

    def test_chybejici_casti(self) -> None:
        """Jedna chybějící nebo neplatná věc = jeden jasný nález."""
        pripady = (
            ({"brand/brand-guidelines.md": None}, "brand/brand-guidelines.md"),
            ({"brand/brand-guidelines.md": "   \n"}, "prázdný brand/brand-guidelines.md"),
            ({"brand/tokens.json": None}, "chybí brand/tokens.json"),
            ({"brand/tokens.json": "{"}, "není platný JSON"),
            ({"brand/tokens.json": "[]"}, "neprázdný JSON objekt"),
            ({"brand/logo/symbol.svg": None}, "chybí adresář brand/logo/"),
            ({"brand/logo/symbol.svg": None, "brand/logo/a.png": "x"}, "žádné vektorové logo"),
            ({"brand/fonts/font.woff2": None, "brand/fonts/OFL.txt": None}, "brand/fonts/"),
            ({"brand/fonts/font.woff2": None}, "neobsahuje žádné písmo"),
            ({"brand/fonts/OFL.txt": None}, "licenční soubor písma"),
            ({"src/data/brand.test.ts": None}, "automatický test nebo skript"),
        )
        for zmeny, hlaska in pripady:
            with self.subTest(hlaska=hlaska):
                kod, vystup = spust(zmeny)
                self.assertEqual(kod, 1, vystup)
                self.assertIn(hlaska, vystup)
                self.assertIn("nálezů 1)", vystup)


if __name__ == "__main__":
    unittest.main()
