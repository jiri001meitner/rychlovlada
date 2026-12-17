"""Kontrola, že stránka načítá jen CSS a JS, které používá (kontrola_rozdeleni.py)."""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_rozdeleni import projdi
from rozdeleni.css import nepouzite
from rozdeleni.duplicity import Duplicity
from rozdeleni.js import zbytecne
from rozdeleni.selektory import pozadavky, rozdel
from rozdeleni.stranka import nacti

CSS = """
@layer components {
  .karta, .jinde { color: red }
  @media (width >= 40em) { .pravni-text { margin: 0 } }
  .menu.open { display: block }
  button:not(.skryte) { color: blue }
  [aria-invalid=true] { outline: 1px solid }
}
@font-face { font-family: X; src: url(x.woff2) }
@keyframes k { from { opacity: 0 } to { opacity: 1 } }
"""
JS_MENU = (
    "import './spolecne.js';document.querySelector('.menu').classList.add(`open`);"
)
JS_GALERIE = "document.getElementById('mrizka');document.querySelectorAll('.karta')"


class Dist:
    def __enter__(self) -> pathlib.Path:
        self._tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self._tmp.name)
        (d / "a").mkdir()
        (d / "a/s.css").write_text(CSS)
        (d / "a/menu.js").write_text(JS_MENU)
        (d / "a/spolecne.js").write_text("export const x = 'aria-invalid';")
        (d / "a/galerie.js").write_text(JS_GALERIE)
        (d / "index.html").write_text(
            '<link rel="stylesheet" href="/a/s.css"><nav class="menu"></nav><div class="karta"></div>'
            '<button></button><script type="module" src="/a/menu.js"></script>'
            '<script type="module" src="/a/galerie.js"></script>'
        )
        return d

    def __exit__(self, *_: object) -> None:
        self._tmp.cleanup()


class Selektory(unittest.TestCase):
    def test_rozdeleni_seznamu(self) -> None:
        self.assertEqual(rozdel(".a, .b:is(.c, .d)"), [".a", ".b:is(.c, .d)"])

    def test_not_nic_nevyzaduje(self) -> None:
        self.assertEqual(pozadavky("button:not(.x, .y)"), [])

    def test_escapovani_a_atributy(self) -> None:
        self.assertEqual(
            pozadavky(r".md\:w-1[data-X='a.b']"), [("t", "md:w-1"), ("a", "data-x")]
        )


class Stranka(unittest.TestCase):
    def test_css_nepouzite_na_strance(self) -> None:
        with Dist() as d:
            s = nacti(d, d / "index.html")
            sel = [x[1] for x in nepouzite(s)]
        self.assertEqual(
            sel, ["@layer components › @media (width >= 40em) › .pravni-text"]
        )

    def test_trida_a_atribut_ze_skriptu_staci(self) -> None:
        with Dist() as d:
            s = nacti(d, d / "index.html")
        self.assertTrue(s.zna("t", "open"))
        self.assertTrue(s.zna("a", "aria-invalid"))  # statický import se načte

    def test_dynamicky_import_se_nacte(self) -> None:
        """Modul načtený až za běhu (`import('/x.js' + verze)`) přidává třídy téže stránce."""
        with Dist() as d:
            (d / "a/lina.js").write_text("export const t = 'lina-trida';")
            (d / "a/menu.js").write_text(JS_MENU + "const v='?v=1';await import('/a/lina.js' + v);")
            s = nacti(d, d / "index.html")
        self.assertTrue(s.zna("t", "lina-trida"))

    def test_vazba_vue_a_alpine(self) -> None:
        """Třída, id a atribut z vazby (`:class`, `v-bind:id`, `x-bind:aria-expanded`) jsou na stránce."""
        with Dist() as d:
            (d / "v.html").write_text(
                '''<tr :class="{'radek-zaplaceno': v.paid, 'radek-nezaplaceno': !v.paid}"></tr>'''
                '''<i :class="shown ? 'bi-eye-slash' : 'bi-eye'"></i><div v-bind:id="'panel-' + k"></div>'''
                '<button x-bind:aria-expanded="open"></button>'
            )
            s = nacti(d, d / "v.html")
        for trida in ("radek-zaplaceno", "radek-nezaplaceno", "bi-eye-slash", "bi-eye"):
            self.assertTrue(s.zna("t", trida), trida)
        self.assertTrue(s.zna("i", "panel-"))
        self.assertTrue(s.zna("a", "aria-expanded"))
        self.assertFalse(s.zna("t", "jina-trida"))

    def test_skript_hleda_prvek_ktery_chybi(self) -> None:
        with Dist() as d:
            s = nacti(d, d / "index.html")
            nalezy = zbytecne(s)
        # Jeden chybějící prvek stačí, i když jiný skript najde (.karta je na stránce).
        self.assertEqual(nalezy, [("a/galerie.js", ["#mrizka"])])

    def test_ignore_plati_i_pro_dotaz_skriptu(self) -> None:
        """Prvek, který skript vytvoří z odpovědi API, statická analýza nevidí."""
        with Dist() as d:
            nalezy, _ = projdi(d, [d / "index.html"], [re.compile(r"^#mrizka$"), re.compile(r"pravni-text")])
        self.assertEqual(nalezy, {})

    def test_vlozeny_styl_ve_dvou_strankach_je_duplicita(self) -> None:
        with Dist() as d:
            for n in ("a.html", "b.html"):
                (d / n).write_text(
                    '<link rel="stylesheet" href="/a/s.css"><style>.x{color:red}</style>'
                )
            dup = Duplicity()
            for n in ("a.html", "b.html"):
                dup.pridej(nacti(d, d / n), n)
        # Sdílený soubor s.css se nepočítá, jen pravidlo vložené do obou stránek.
        self.assertEqual([(k, n) for k, n, _ in dup.nalezy()], [(".x{color:red}", 2)])

    def test_nevyuzitost_se_posuzuje_za_sablonu(self) -> None:
        with Dist() as d:
            (d / "a/p.css").write_text(".zastupna{color:red}")
            (d / "a/q.css").write_text(".zastupna{color:red}.jina{color:blue}")
            # Šablona P: zástupná fotka jen na jedné ze dvou stránek, to stačí.
            (d / "p1.html").write_text(
                '<link rel="stylesheet" href="/a/p.css"><div class="zastupna"></div>'
            )
            (d / "p2.html").write_text(
                '<link rel="stylesheet" href="/a/p.css"><div></div>'
            )
            # Šablona Q: .jina na žádné její stránce, to je nález.
            (d / "q1.html").write_text(
                '<link rel="stylesheet" href="/a/q.css"><div class="zastupna"></div>'
            )
            stranky = [d / n for n in ("p1.html", "p2.html", "q1.html")]
            nalezy, _ = projdi(d.resolve(), stranky, [])
        self.assertEqual(
            {tuple(v): [sel for _, sel, _ in css] for (css, _), v in nalezy.items()},
            {("q1.html",): [".jina"]},
        )

    def test_varianta_vykreslene_komponenty_neni_nalez(self) -> None:
        with Dist() as d:
            (d / "a/k.css").write_text(
                ".hero[data-astro-cid-x1].dlouhy{color:red}.jina[data-astro-cid-y2]{color:red}"
            )
            (d / "k.html").write_text(
                '<link rel="stylesheet" href="/a/k.css"><h1 class="hero" data-astro-cid-x1></h1>'
            )
            sel = [x[1] for x in nepouzite(nacti(d, d / "k.html"))]
        # .dlouhy je varianta vykreslené komponenty x1; komponenta y2 na stránce není.
        self.assertEqual(sel, [".jina[data-astro-cid-y2]"])


if __name__ == "__main__":
    unittest.main()
