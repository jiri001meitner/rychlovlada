"""Testy pro kontrola_sitemapy.py."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import ModuleType


def _load_ks() -> ModuleType:
    path = Path(__file__).resolve().parent.parent / "kontrola_sitemapy.py"
    spec = importlib.util.spec_from_file_location("kontrola_sitemapy", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Nelze načíst modul {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["kontrola_sitemapy"] = module
    spec.loader.exec_module(module)
    return module


ks = _load_ks()


def _write_site(root: Path, xml: str, pages: dict[str, str] | None = None) -> None:
    (root / "sitemap-0.xml").write_text(xml, "utf-8")
    for rel, html in (pages or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, "utf-8")


class TestParseW3C(unittest.TestCase):
    """Validace formátu W3C Datetime."""

    def test_valid_formats(self) -> None:
        """Přijme datum i čas s časovou zónou Z či ±hh:mm."""
        self.assertIsNotNone(ks.parse_w3c_datetime("2025-11-29"))
        self.assertIsNotNone(ks.parse_w3c_datetime("2025-11-29T10:26:52Z"))
        self.assertIsNotNone(ks.parse_w3c_datetime("2025-11-29T10:26:52.123Z"))
        self.assertIsNotNone(ks.parse_w3c_datetime("2026-10-25T00:00:00+02:00"))

    def test_invalid_formats(self) -> None:
        """Odmítne čas bez zóny, bez dvojtečky v offsetu i neexistující datum."""
        self.assertIsNone(ks.parse_w3c_datetime("2025-11-29T10:26:52"))
        self.assertIsNone(ks.parse_w3c_datetime("2025-11-29T10:26:52+0000"))
        self.assertIsNone(ks.parse_w3c_datetime("2025-02-30"))
        self.assertIsNone(ks.parse_w3c_datetime("29.11.2025"))


class TestCheckDist(unittest.TestCase):
    """Kontroly nad sestaveným adresářem."""

    def test_valid_article_and_omitted_static(self) -> None:
        """Článek se shodným dateModified a statická stránka bez lastmod projdou."""
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://example.cz/clanek/</loc>"
            "<lastmod>2025-11-29T00:00:00Z</lastmod></url>"
            "<url><loc>https://example.cz/kontakt/</loc></url>"
            "</urlset>"
        )
        html = (
            '<html><head><script type="application/ld+json">'
            '{"@type":"BlogPosting","dateModified":"2025-11-29"}'
            "</script></head></html>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml, {"clanek/index.html": html, "kontakt/index.html": "<html/>"})
            urls, with_lm, chyby, _ = ks.check_dist(root)
            self.assertEqual((urls, with_lm, chyby), (2, 1, []))

    def test_mismatch_and_missing_with_jsonld(self) -> None:
        """Nahlásí rozpor i chybějící lastmod při existujícím dateModified."""
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://example.cz/a/</loc><lastmod>2025-12-08</lastmod></url>"
            "<url><loc>https://example.cz/b/</loc></url>"
            "</urlset>"
        )
        html_a = (
            '<script type="application/ld+json">'
            '{"@type":"BlogPosting","dateModified":"2025-11-29T00:00:00.000Z"}'
            "</script>"
        )
        html_b = (
            '<script type="application/ld+json">'
            '{"@graph":[{"@type":"WebPage","dateModified":"2025-10-01"}]}'
            "</script>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml, {"a/index.html": html_a, "b/index.html": html_b})
            _, _, chyby, _ = ks.check_dist(root)
            self.assertEqual(len(chyby), 2)

    def test_cluster_build_time_and_future(self) -> None:
        """Odhalí shluk času buildu i datum v budoucnosti."""
        ts = "2026-12-19T22:36:59.780Z"
        items = "".join(
            f"<url><loc>https://example.cz/p{i}/</loc><lastmod>{ts}</lastmod></url>"
            for i in range(6)
        )
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml)
            _, _, chyby, _ = ks.check_dist(root)
            self.assertTrue(any("hromadné časové razítko" in c for c in chyby))

        future = (date.today() + timedelta(days=5)).isoformat()
        xml_f = (
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<url><loc>https://example.cz/</loc><lastmod>{future}</lastmod></url>"
            "</urlset>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml_f)
            _, _, chyby, _ = ks.check_dist(root)
            self.assertTrue(any("budoucnosti" in c for c in chyby))

    def test_midnight_same_date_not_flagged(self) -> None:
        """Stejné datum půlnoci UTC (např. překlady právní stránky) projde."""
        items = "".join(
            f"<url><loc>https://example.cz/l{i}/legal/</loc>"
            "<lastmod>2026-12-20T00:00:00.000Z</lastmod></url>"
            for i in range(12)
        )
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml)
            _, _, chyby, _ = ks.check_dist(root)
            self.assertEqual(chyby, [])

    def test_sitemapindex_mismatch(self) -> None:
        """Odhalí lastmod v sitemapindex novější než maximum dílčí sitemapy."""
        now_s = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        xml_sub = (
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://example.cz/</loc><lastmod>2025-05-01</lastmod></url>"
            "</urlset>"
        )
        xml_idx = (
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<sitemap><loc>https://example.cz/sitemap-0.xml</loc>"
            f"<lastmod>{now_s}</lastmod></sitemap>"
            "</sitemapindex>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_site(root, xml_sub)
            (root / "sitemap-index.xml").write_text(xml_idx, "utf-8")
            _, _, chyby, _ = ks.check_dist(root)
            self.assertTrue(any("novější než maximum" in c for c in chyby))


if __name__ == "__main__":
    unittest.main()
