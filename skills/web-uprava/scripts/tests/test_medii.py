"""Testy pro `kontrola_medii.py`."""

from __future__ import annotations

import gzip
import importlib.util
import shutil
import subprocess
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
    script = (
        "const f=require('node:fs'),z=require('node:zlib'),p=process.argv[1],r=f.readFileSync(p);"
        "f.writeFileSync(p+'.zst',z.zstdCompressSync(r));"
        "f.writeFileSync(p+'.br',z.brotliCompressSync(r));f.writeFileSync(p+'.gz',z.gzipSync(r));"
    )
    node = shutil.which("node")
    assert node is not None
    subprocess.run([node, "-e", script, str(path)], check=True)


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
            for name, size in (("a-400.avif", 5), ("a-400.webp", 9), ("a.webp", 9)):
                (dist / name).write_bytes(b"x" * size)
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
            self.assertIn("chybí srcset/sizes", "\n".join(errs))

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
            self.assertIn("chybí sizes", "\n".join(errs))

    def test_fail_old_bitmap_file(self) -> None:
        """Nahlásí každý soubor JPEG a PNG, i když na něj nic neodkazuje."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            for name in ("ikona.png", "sdileni.JPG", "foto.webp", "foto.avif", "znak.svg"):
                (dist / name).write_bytes(b"x")
            _, _, errs = mod.check_dist(dist, precompressed=False)
            self.assertEqual(len(errs), 2)

    def test_png_only_as_site_icon(self) -> None:
        """PNG projde jen jako ikona ze stránky nebo manifestu, jinde a v JPEG ne."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            for name in ("touch.png", "i-192.png", "foto.png", "ikona.jpg"):
                (dist / name).write_bytes(b"x")
            (dist / "index.html").write_text(
                '<link rel="apple-touch-icon" href="/touch.png"><link rel="icon" href="/ikona.jpg">',
                "utf-8",
            )
            (dist / "site.webmanifest").write_text('{"icons": [{"src": "/i-192.png"}]}', "utf-8")
            errs = "\n".join(mod.check_dist(dist, precompressed=False)[2])
            self.assertIn("foto.png", errs)
            self.assertIn("ikona.jpg", errs)
            self.assertNotIn("touch.png", errs)
            self.assertNotIn("i-192.png", errs)

    def test_fail_missing_sidecars_skips_tiny_and_binary(self) -> None:
        """Nahlásí chybějící `.zst`/`.br`, přeskočí malé a binární soubory."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "robots.txt").write_text("User-agent: *\nAllow: /\n", "utf-8")
            (dist / "font.woff2").write_bytes(b"0" * 500)
            (dist / "photo.webp").write_bytes(b"0" * 500)
            app_js = dist / "app.js"
            app_js.write_text("console.log('hello');\n" * 20, "utf-8")
            app_js.with_name("app.js.gz").write_bytes(gzip.compress(app_js.read_bytes()))
            _, comp_c, errs = mod.check_dist(dist, images=False)
            self.assertEqual(comp_c, 1)
            self.assertEqual(len(errs), 1)
            self.assertIn(".zst, .br", errs[0])

    def test_fail_stale_broken_and_orphan_variants(self) -> None:
        """Nahlásí zastaralou, poškozenou a osiřelou variantu."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            app_js = dist / "app.js"
            app_js.write_text("console.log('stary');\n" * 20, "utf-8")
            _write_sidecars(app_js)
            self.assertEqual(mod.check_dist(dist, images=False)[2], [])
            app_js.write_text("console.log('novy');\n" * 20, "utf-8")
            app_js.with_name("app.js.gz").write_bytes(b"poskozeno")
            (dist / "zrusena.css.br").write_bytes(b"x")
            errs = "\n".join(mod.check_dist(dist, images=False)[2])
            self.assertIn("app.js.zst: má jiný obsah", errs)
            self.assertIn("app.js.br: má jiný obsah", errs)
            self.assertIn("app.js.gz: nejde rozbalit", errs)
            self.assertIn("zrusena.css.br: varianta bez originálu", errs)


if __name__ == "__main__":
    unittest.main()
