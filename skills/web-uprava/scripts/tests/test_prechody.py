"""Kontrola přechodu mezi stránkami (kontrola_prechodu.py)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_prechodu import nalezy, nalezy_css

PRAVIDLO = "@view-transition{navigation:auto}"
CASTI = "::view-transition-group(*),::view-transition-old(*),::view-transition-new(*)"
BEZ = CASTI + "{animation:none}"


class PrechodyCssTest(unittest.TestCase):
    """Pravidlo musí platit vždy a při omezeném pohybu nesmí nic animovat."""

    def test_v_poradku(self) -> None:
        for css in (
            PRAVIDLO + BEZ,
            "@layer base{html{color:red}" + PRAVIDLO + BEZ + "}",
            PRAVIDLO + "@media (prefers-reduced-motion:reduce){" + BEZ + "}",
            PRAVIDLO + "@media (prefers-reduced-motion){" + CASTI + "{animation:none!important}}",
            "/* { */ @view-transition {\n  navigation: auto;\n}\n" + CASTI + " {\n  animation: none;\n}",
        ):
            with self.subTest(css=css):
                self.assertEqual(nalezy_css(css), [])

    def test_nalezy(self) -> None:
        for css, cast in (
            ("html{color:red}", "chybí @view-transition"),
            ("/* " + PRAVIDLO + " */" + BEZ, "chybí @view-transition"),
            ("@media (prefers-reduced-motion:no-preference){" + PRAVIDLO + "}" + BEZ, "jen za podmínky"),
            (PRAVIDLO + "@view-transition{navigation:none}" + BEZ, "vypíná"),
            (PRAVIDLO, "animation: none"),
            (PRAVIDLO + "::view-transition-old(*){animation:none}", "group"),
            (PRAVIDLO + "@media (prefers-reduced-motion:no-preference){" + BEZ + "}", "animation: none"),
            (PRAVIDLO + "@media print{" + BEZ + "}", "animation: none"),
        ):
            with self.subTest(css=css):
                nalez = nalezy_css(css)
                self.assertEqual(len(nalez), 1)
                self.assertIn(cast, nalez[0])


class PrechodyStrankyTest(unittest.TestCase):
    """Kontroluje se každá stránka webu, i budoucí."""

    def test_stranky(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            dist = pathlib.Path(d)
            (dist / "a").mkdir()
            (dist / "web.css").write_text(PRAVIDLO + BEZ, encoding="utf-8")
            hlava = "<title>x</title>"
            for jmeno, obsah in {
                "index.html": hlava + '<link rel="stylesheet" href="/web.css?v=1">',
                "a/index.html": hlava + '<link rel="stylesheet" href="../web.css">',
                "styl.html": hlava + "<style>" + PRAVIDLO + BEZ + "</style>",
                "stara.html": hlava + '<meta http-equiv="refresh" content="0;url=/">',
                "google123.html": "google-site-verification: google123.html",
            }.items():
                (dist / jmeno).write_text(obsah, encoding="utf-8")
            self.assertEqual(nalezy(dist), (3, {}))
            (dist / "nova.html").write_text(hlava, encoding="utf-8")
            (dist / "tisk.html").write_text(
                hlava + '<link rel="stylesheet" media="print" href="/web.css">', encoding="utf-8")
            pocet, podle_nalezu = nalezy(dist)
            self.assertEqual(pocet, 5)
            self.assertEqual([*podle_nalezu.values()], [["nova.html", "tisk.html"]])


if __name__ == "__main__":
    unittest.main()
