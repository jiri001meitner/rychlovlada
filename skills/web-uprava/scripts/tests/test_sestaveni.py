"""Kontrola jediného sestavení (kontrola_sestaveni.py)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_sestaveni import nalezy_projektu, nalezy_webu

UVOD = '<link rel="canonical" href="https://web.cz/"><a href="/kontakt/">x</a><a href="https://jiny.cz/">y</a>'


class SestaveniTest(unittest.TestCase):
    """Jedno sestavení, adresa jen v datech, vydání použitelné na testu i ostrém webu."""

    def setUp(self) -> None:
        docasny = tempfile.TemporaryDirectory()
        self.addCleanup(docasny.cleanup)
        self.koren = pathlib.Path(docasny.name)
        self.dist = self.koren / "dist"
        self.dist.mkdir()
        self.projekt({"build": "astro build && node x.ts", "verify": "npm run build"}, "  site: SITE.origin,\n")
        self.zapis(UVOD)

    def projekt(self, skripty: dict[str, str], konfigurace: str) -> None:
        (self.koren / "package.json").write_text(json.dumps({"scripts": skripty}), encoding="utf-8")
        (self.koren / "astro.config.ts").write_text(konfigurace, encoding="utf-8")

    def zapis(self, html: str, jmeno: str = "index.html") -> None:
        (self.dist / jmeno).write_text(html, encoding="utf-8")

    def test_v_poradku(self) -> None:
        (self.dist / "robots.txt").write_text("User-agent: *\nDisallow: /hledat/\n", encoding="utf-8")
        self.zapis('<meta name="robots" content="noindex">', "404.html")
        self.assertEqual(nalezy_projektu(self.koren) + nalezy_webu(self.dist), [])

    def test_projekt(self) -> None:
        for skripty, konfigurace, pocet in (
            ({"build": "astro build", "build:prod": "astro build"}, "site,", 1),
            ({"build": "astro build", "build:prod": "SITE_URL=https://web.cz astro build"}, "site,", 2),
            ({"build": "astro build"}, "const site = process.env.SITE_URL ?? 'https://web.cz';", 1),
            ({"build": "astro build"}, "export default {\n  site: 'https://web.cz',\n}", 1),
            ({"build": "astro build"}, "// site: 'https://web.cz'\nsite: web.origin,", 0),
        ):
            with self.subTest(skripty=skripty, konfigurace=konfigurace):
                self.projekt(skripty, konfigurace)
                self.assertEqual(len(nalezy_projektu(self.koren)), pocet)

    def test_web(self) -> None:
        for html in (
            "<title>bez kanonické</title>",
            UVOD + '<meta name="robots" content="noindex,nofollow">',
            UVOD + '<a href="https://web.cz/kontakt/">x</a>',
            UVOD + '<img src="//web.cz/a.webp">',
            UVOD + '<link rel="stylesheet" href="https://web.cz/a.css">',
        ):
            with self.subTest(html=html):
                self.zapis(html)
                self.assertEqual(len(nalezy_webu(self.dist)), 1)

    def test_robots_a_cizi_kanonicka(self) -> None:
        (self.dist / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        self.zapis('<link rel="canonical" href="https://test.web.cz/a/">', "a.html")
        self.assertEqual(len(nalezy_webu(self.dist)), 2)


if __name__ == "__main__":
    unittest.main()
