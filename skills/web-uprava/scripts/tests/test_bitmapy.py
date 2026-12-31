"""Testy pravidla „bitmapy v AVIF s náhradou WebP“ (`bitmapy_html.py`)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bitmapy_html import (
    BIGGER,
    MISSING,
    RULE,
    SMALL,
    WIDTHS,
    BitmapParser,
    css_block_findings,
    css_blocks,
)
from kontrola_medii import check_dist

AVIF = '<source type="image/avif" srcset="/a.avif 400w" sizes="100vw">'
WEBP = '<source type="image/webp" srcset="/a.webp 400w" sizes="100vw">'


def css_findings(css: str) -> list[tuple[str, str]]:
    """Nálezy ve všech blocích stylu."""
    return [f for block in css_blocks(css) for f in css_block_findings(block)]


def _count(html: str) -> int:
    parser = BitmapParser()
    parser.feed(html)
    return sum(RULE in reason for _, reason in parser.findings)


class TestBitmapy(unittest.TestCase):
    """AVIF i WebP musí být vždy obojí."""

    def test_picture(self) -> None:
        """Projde jen AVIF jako první zdroj a WebP v `<img>`."""
        ok = (
            f'<picture>{AVIF}{WEBP}<img src="/a.webp" alt=""></picture>',
            f'<picture>{AVIF}<img src="/a.webp" alt=""></picture>',
        )
        bad = (
            f'<picture>{WEBP}<img src="/a.webp" alt=""></picture>',
            f'<picture>{WEBP}{AVIF}<img src="/a.webp" alt=""></picture>',
            f'<picture>{AVIF}{WEBP}<img src="/a.jpg" alt=""></picture>',
            f'<picture>{AVIF}<img src="/a.avif" alt=""></picture>',
        )
        self.assertEqual([_count(h) for h in ok], [0] * len(ok))
        self.assertEqual([_count(h) for h in bad], [1] * len(bad))

    def test_plain_img(self) -> None:
        """Samotný `<img>` nemá náhradu; SVG, `data:` a `<noscript>` se nehlásí."""
        for ext in ("webp", "avif", "jpg", "png"):
            self.assertEqual(_count(f'<img src="/a.{ext}" srcset="/a.{ext} 2x" alt="">'), 1)
        self.assertEqual(_count('<img src="/a.svg" alt=""><img src="data:image/png;base64,x">'), 0)
        self.assertEqual(_count('<noscript><img src="//m1.example/t?rec=1"></noscript>'), 0)

    def test_background(self) -> None:
        """Pozadí v atributu, `<style>` i souboru CSS."""
        both = "background-image:url(/a.webp);background-image:image-set("
        both += "url('/a.avif') type('image/avif'),url('/a.webp') type('image/webp'))"
        self.assertEqual(_count(f'<header style="{both}"></header>'), 0)
        self.assertEqual(
            _count("<header style=\"background-image: url('/a,b.webp')\"></header>"), 1
        )
        self.assertEqual(_count("<style>.a{background:url(/a.png)}</style>"), 1)
        self.assertEqual(css_findings(f"@media print{{.a{{{both}}}}}"), [])
        self.assertEqual(len(css_findings('.a{background:url("/a.avif")}')), 1)
        self.assertEqual(css_findings("/* .a{background:url(a.png)} */.b{src:url(f.woff2)}"), [])

    def test_mark(self) -> None:
        """Jen WebP projde se značkou sestavení; značka neomluví JPEG."""
        img = '<img src="/a.{0}" srcset="/a.{0} 400w" sizes="100vw" alt="" data-bez-avif>'
        self.assertEqual(_count(img.format("webp")), 0)
        self.assertEqual(_count(img.format("jpg")), 1)
        self.assertEqual(css_findings(".a{--bez-avif: 1;background:url(/a.webp)}"), [])
        self.assertEqual(len(css_findings(".a{--bez-avif: 1;background:url(/a.png)}")), 1)

    def test_bigger_avif(self) -> None:
        """AVIF stejný nebo větší než WebP je chyba, v HTML i v CSS."""
        css = ".a{background:image-set(url(/a.avif) type('image/avif'),url(/a.webp))}"
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            page = f'<picture>{AVIF}<img src="/a.webp" srcset="/a.webp 400w" sizes="9em" alt=""></picture>'
            (dist / "index.html").write_text(page, "utf-8")
            (dist / "s.css").write_text(css, "utf-8")
            (dist / "a.webp").write_bytes(b"x" * 100)
            for size, count in ((99, 0), (100, 2), (101, 2)):
                (dist / "a.avif").write_bytes(b"x" * size)
                errs = check_dist(dist, precompressed=False)[2]
                self.assertEqual(sum(BIGGER in e for e in errs), count, errs)

    def test_all_sizes(self) -> None:
        """Oba formáty mají stejné šířky, i malou, a každý soubor existuje."""
        page = '<picture><source type="image/avif" srcset="{0}" sizes="9em">'
        page += '<img src="/a.webp" srcset="{1}" sizes="9em" alt=""></picture>'
        both = page.format("/a.avif 400w, /b.avif 800w", "/a.webp 400w, /b.webp 800w")
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)

            def errors(html: str) -> str:
                (dist / "index.html").write_text(html, "utf-8")
                return "\n".join(check_dist(dist, precompressed=False)[2])

            for name, size in (("a.avif", 5), ("b.avif", 5), ("a.webp", 9), ("b.webp", 9)):
                (dist / name).write_bytes(b"x" * size)
            self.assertEqual(errors(both), "")
            self.assertIn(WIDTHS, errors(page.format("/b.avif 800w", "/a.webp 400w, /b.webp 800w")))
            self.assertIn(WIDTHS, errors(page.format("/a.avif 400w, /b.avif 800w", "/a.webp 400w")))
            self.assertIn(SMALL, errors(page.format("/b.avif 800w", "/b.webp 800w")))
            (dist / "b.webp").unlink()
            self.assertIn(f"/b.webp: {MISSING}", errors(both))


if __name__ == "__main__":
    unittest.main()
