"""Testy pro `otisky_medii.py`."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "otisky_medii.py"
OTISK = "2d711642"  # sha256 obsahu „x“


def spust(telo: str, *volby: str) -> tuple[int, str, str]:
    """Kód, výpis a stránka po běhu nástroje."""
    with tempfile.TemporaryDirectory() as tmp:
        stranka = Path(tmp, "index.html")
        stranka.write_text(f'<head><meta charset="utf-8"></head>{telo}', encoding="utf-8")
        for jmeno in ("a.webp", "b c.avif", "a.0123abcd.webp", "s.svg"):
            Path(tmp, jmeno).write_text("x", encoding="utf-8")
        beh = subprocess.run(
            [sys.executable, "-I", str(SKRIPT), tmp, *volby],
            capture_output=True,
            text=True,
            check=False,
        )
        if not volby and not list(Path(tmp, "_astro").glob("obrazky-hned.*.js")):
            raise AssertionError("chybí soubor skriptu")
        return beh.returncode, beh.stdout + beh.stderr, stranka.read_text(encoding="utf-8")


class TestOtisky(unittest.TestCase):
    """Otisk dostane každý místní obrázek, který stránka zobrazuje."""

    def test_vsechny_zapisy(self) -> None:
        """Adresa v src, srcset, poster, data-* i přednačtení."""
        for telo, cekani in (
            ('<img src="/a.webp">', f'src="/a.webp?v={OTISK}"'),
            ("<img src='a.webp'>", f"src='a.webp?v={OTISK}'"),
            (
                '<source srcset="/a.webp 400w, /b%20c.avif 800w">',
                f'srcset="/a.webp?v={OTISK} 400w, /b%20c.avif?v={OTISK} 800w"',
            ),
            ('<video poster="/a.webp">', f'poster="/a.webp?v={OTISK}"'),
            ('<button data-velky="/a.webp">', f'data-velky="/a.webp?v={OTISK}"'),
            ('<link rel="preload" href="/a.webp">', f'href="/a.webp?v={OTISK}"'),
            ('<use href="/s.svg#znak">', f'href="/s.svg?v={OTISK}#znak"'),
            ('<img src="/a.webp?v=stary">', f'src="/a.webp?v={OTISK}"'),
        ):
            with self.subTest(telo=telo):
                self.assertIn(cekani, spust(telo)[2])

    def test_beze_zmeny(self) -> None:
        """Stálé adresy, cizí obrázky a soubory s otiskem v názvu."""
        for telo in (
            '<a href="/a.webp">',
            '<meta property="og:image" content="/a.webp">',
            '<link rel="icon" href="/s.svg">',
            '<img src="https://x.cz/a.webp">',
            '<img src="/_astro/a.webp">',
            '<img src="/a.0123abcd.webp">',
            '<img src="data:image/gif;base64,R0">',
            "<!-- <img src='/a.webp'> -->",
        ):
            with self.subTest(telo=telo):
                self.assertIn(telo, spust(telo)[2])

    def test_skript_jen_u_linych(self) -> None:
        """Skript dostane jednou jen stránka s líným obrázkem."""
        _, _, web = spust('<img src="/a.webp" loading="lazy">' * 2)
        self.assertEqual(web.count('<meta charset="utf-8"><script src="/_astro/obrazky-hned.'), 1)
        self.assertNotIn("obrazky-hned", spust('<img src="/a.webp">')[2])

    def test_kontrola(self) -> None:
        """Kontrola hlásí chybějící otisk i skript a nic nemění."""
        kod, vystup, web = spust('<img src="/a.webp" loading="lazy">', "--kontrola")
        self.assertEqual(kod, 1)
        self.assertIn("bez platného otisku", vystup)
        self.assertIn("bez skriptu obrazky-hned", vystup)
        self.assertNotIn("?v=", web)
        self.assertEqual(spust(f'<img src="/a.webp?v={OTISK}">', "--kontrola")[0], 0)


if __name__ == "__main__":
    unittest.main()
