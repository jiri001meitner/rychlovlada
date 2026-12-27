"""Testy pro `kontrola_medii.py`."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType


def _load_module() -> ModuleType:
    path = Path(__file__).resolve().parent.parent / "kontrola_medii.py"
    spec = importlib.util.spec_from_file_location("kontrola_medii", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["kontrola_medii"] = module
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _write_sidecars(path: Path) -> None:
    for ext in (".zst", ".br", ".gz"):
        path.with_name(path.name + ext).write_bytes(b"ok")


class TestKontrolaMedii(unittest.TestCase):
    """Ověření pravidel obrázků a předkomprese."""

    def test_pass_picture_and_precompressed(self) -> None:
        """Projde `<picture>` se zdroji a všemi sidecary."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            html = (
                "<!doctype html><html><body>"
                '<picture><source type="image/avif" srcset="/a-400.avif 400w" sizes="100vw">'
                '<source type="image/webp" srcset="/a-400.webp 400w" sizes="100vw">'
                '<img src="/a.webp" alt="A" width="400" height="300"></picture>'
                '<img src="/logo.svg" alt="" width="32" height="32">'
                + ("<p>text</p>" * 30)
                + "</body></html>"
            )
            page = dist / "index.html"
            page.write_text(html, "utf-8")
            _write_sidecars(page)
            _html_c, comp_c, errs = mod.check_dist(dist)
            self.assertEqual(errs, [])
            self.assertEqual(comp_c, 1)

    def test_fail_img_without_srcset(self) -> None:
        """Nahlásí rastrový `<img>` bez `srcset`/`sizes`."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            page = dist / "index.html"
            page.write_text(
                '<!doctype html><html><body><img src="/media/foto.webp" alt="F"></body></html>',
                "utf-8",
            )
            _, _, errs = mod.check_dist(dist, precompressed=False)
            self.assertEqual(len(errs), 1)
            self.assertIn("chybí srcset/sizes", errs[0])

    def test_fail_w_descriptor_without_sizes(self) -> None:
        """Nahlásí `srcset` s deskriptory `w` bez `sizes`."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            page = dist / "index.html"
            page.write_text(
                '<img src="/a.webp" srcset="/a-400.webp 400w, /a-800.webp 800w" alt="A">',
                "utf-8",
            )
            _, _, errs = mod.check_dist(dist, precompressed=False)
            self.assertEqual(len(errs), 1)
            self.assertIn("chybí sizes", errs[0])

    def test_fail_jpeg_without_modern_variant(self) -> None:
        """Nahlásí JPEG bez AVIF nebo WebP zdroje."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            page = dist / "index.html"
            page.write_text(
                '<img src="/a.jpg" srcset="/a-400.jpg 400w" sizes="100vw" alt="A">',
                "utf-8",
            )
            _, _, errs = mod.check_dist(dist, precompressed=False)
            self.assertEqual(len(errs), 1)
            self.assertIn("AVIF nebo WebP", errs[0])

    def test_fail_missing_sidecars_skips_tiny_and_binary(self) -> None:
        """Nahlásí chybějící `.zst`/`.br`, přeskočí malé a binární soubory."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "robots.txt").write_text("User-agent: *\nAllow: /\n", "utf-8")
            (dist / "font.woff2").write_bytes(b"0" * 500)
            (dist / "photo.webp").write_bytes(b"0" * 500)
            app_js = dist / "app.js"
            app_js.write_text("console.log('hello');\n" * 20, "utf-8")
            app_js.with_name("app.js.gz").write_bytes(b"gz")
            _, comp_c, errs = mod.check_dist(dist, images=False)
            self.assertEqual(comp_c, 1)
            self.assertEqual(len(errs), 1)
            self.assertIn(".zst, .br", errs[0])


if __name__ == "__main__":
    unittest.main()
