"""Testy pro `texty/spust_texty.sh`: texty mimo kód a přeložitelná data."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GIT = shutil.which("git") or "git"
BASH = shutil.which("bash") or "bash"
SKRIPT = Path(__file__).resolve().parent.parent / "texty" / "spust_texty.sh"
STRANKA = "---\nimport t from '../data/cs/web';\n---\n<h1>{t.nadpis}</h1>\n"
WEB: dict[str, str] = {
    "src/pages/index.astro": STRANKA,
    "src/data/kontakt.json": json.dumps({"name": "Jan Novák", "telefon": "+420 1"}),
    "src/data/jazyky.ts": "export const LOCALES = ['cs', 'en'] as const;\n",
    "src/data/cs/web.ts": "export const WEB = { nadpis: 'Vítejte', stav: '{videt} z {celkem}' };\n",
}


def git(koren: str, *args: str) -> None:
    """Git v testovacím projektu."""
    jmeno = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
    subprocess.run([GIT, "-C", koren, *jmeno, *args], check=True, capture_output=True)


def spust(
    zmeny: dict[str, str], *volby: str, pred: dict[str, str] | None = None
) -> tuple[int, str]:
    """Commitne web se soubory `pred`, provede změny a pustí kontrolu."""
    with tempfile.TemporaryDirectory() as tmp:
        for krok in ({**WEB, **(pred or {})}, zmeny):
            for jmeno, obsah in krok.items():
                cil = Path(tmp, jmeno)
                cil.parent.mkdir(parents=True, exist_ok=True)
                cil.write_text(obsah, encoding="utf-8")
            if krok is not zmeny:
                git(tmp, "init", "-q")
                git(tmp, "add", "-A")
                git(tmp, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "web")
        beh = subprocess.run(
            [BASH, str(SKRIPT), tmp, *volby], capture_output=True, text=True, check=False
        )
        return beh.returncode, beh.stdout + beh.stderr


class TestTexty(unittest.TestCase):
    """Kontrola zastaví nový text v kódu a nepřeložitelná data."""

    def nalez(self, zmeny: dict[str, str], hlaska: str, *volby: str) -> None:
        """Změna musí skončit právě jedním nálezem s hláškou."""
        kod, vystup = spust(zmeny, *volby)
        self.assertEqual(kod, 1, vystup)
        self.assertIn(hlaska, vystup)
        self.assertIn("nálezů 1", vystup)

    def test_cisty_web_projde(self) -> None:
        """Texty v datech jsou v pořádku v obou režimech."""
        for volby in ((), ("--vse",)):
            kod, vystup = spust({}, *volby)
            self.assertEqual(kod, 0, vystup)

    def test_text_v_kodu(self) -> None:
        """Text v šabloně, atributu, hodnotě i zápisu do stránky je nález."""
        for jmeno, kod in (
            ("a.astro", "<p>Ahoj</p>\n"),
            ("b.astro", '<img alt="Obraz" class="jedna druha" />\n'),
            ("c.astro", "---\nconst a = { label: 'Kontakt' };\n---\n<p {a}>{a.label}</p>\n"),
            ("d.astro", "<script is:inline>\n  x.textContent = 'Více';\n</script>\n"),
            ("e.ts", "el.textContent = n > 0 ? ` (zvoleno ${n})` : '';\n"),
        ):
            with self.subTest(soubor=jmeno):
                self.nalez({f"src/{jmeno}": kod}, f"src/{jmeno}:")

    def test_strojove_hodnoty(self) -> None:
        """Hlášky vývojářům, selektory, typy a data JSON-LD textem nejsou."""
        kod = (
            "throw new Error(`dílo ${id} chybí v datech`);\n"
            "el.querySelector('.obal img');\nconst t = 'text/plain';\n"
        )
        sablona = '<X {t} class="a b" />\n<style is:global>\n  .a { color: red; }\n</style>\n'
        vysledek, vystup = spust({"src/a.ts": kod, "src/b.astro": sablona}, "--vse")
        self.assertEqual(vysledek, 0, vystup)

    def test_stary_dluh(self) -> None:
        """Starší text změnu nezastaví, ani přesunutý; nový ano a `--vse` hlásí vše."""
        pred = {"src/stary.astro": "<p>Starý text</p>\n"}
        presun = {"src/stary.astro": "<b></b>\n", "src/novy.astro": "<p>Starý text</p>\n"}
        kod, vystup = spust(presun, pred=pred)
        self.assertEqual(kod, 0, vystup)
        self.assertIn("starších textů v kódu 1", vystup)
        kod, vystup = spust({"src/stary.astro": "<p>Starý text</p><p>Další</p>\n"}, pred=pred)
        self.assertEqual(kod, 1, vystup)
        self.assertIn("„Další“", vystup)
        self.assertNotIn("„Starý text“", vystup)
        self.assertEqual(spust({}, "--vse", pred=pred)[0], 1)

    def test_udaje_a_jazyky(self) -> None:
        """Texty ve společných údajích, lepené věty a rozdíly jazyků."""
        udaje = json.dumps({"popis": "Malíř a grafik"})
        self.nalez({"src/data/a.json": udaje}, "patří do složky jazyka", "--vse")
        volba = ("--vse", "--neprekladat", "popis")
        self.assertEqual(spust({"src/data/a.json": udaje}, *volba)[0], 0)
        web = "export const WEB = { nadpis: 'Welcome', stav: '%s' };\n"
        for soubor, obsah, hlaska in (
            ("cs/web.ts", "export const WEB = { nadpis: 'Vítejte ', stav: '{videt} z {celkem}' };", "lepená"),
            ("en/web.ts", "export const WEB = { nadpis: 'Welcome' };", ".stav: chybí"),
            ("en/web.ts", web % "{videt}", ".stav: místa"),
            ("en/web.ts", web % "Of {celkem}, {videt}" + "function f() {}\n", "je výpočet"),
        ):
            with self.subTest(obsah=obsah):
                self.nalez({f"src/data/{soubor}": obsah}, hlaska)
        useky = "export const P = ['Viz ', { text: 'zde' }, '.'];"
        self.assertEqual(spust({"src/data/cs/p.ts": useky}, "--vse")[0], 0)
        kod, vystup = spust({"src/data/en/web.ts": web % "Of {celkem}, {videt}"}, "--vse")
        self.assertEqual(kod, 0, vystup)

    def test_strojovy_nazev(self) -> None:
        """Název nástroje (`send_inquiry`) není text, jeho popis ano."""
        self.assertEqual(spust({"src/client/n.ts": "export const N = { name: 'send_inquiry' };"}, "--vse")[0], 0)
        self.nalez({"src/client/n.ts": "export const N = { title: 'Services' };"}, "„Services“", "--vse")

    def test_odkaz_na_udaj_jazyka(self) -> None:
        """Údaj ve vlastním jazyce je totéž místo, jiný údaj ne."""
        kod = "export const T = { t: `Tel. ${F.tel%s.cislo}` };\n"
        web = {"src/data/cs/t.ts": kod % ".cs", "src/data/en/t.ts": kod % "['en']"}
        shoda = {"src/data/en/web.ts": "export const WEB = { nadpis: 'W', stav: '{videt} {celkem}' };"}
        vysledek, vystup = spust({**web, **shoda}, "--vse")
        self.assertEqual(vysledek, 0, vystup)
        self.nalez({**web, **shoda, "src/data/en/t.ts": kod % ".cs"}, ".t: místa", "--vse")

    def test_vychozi_jazyk_a_format(self) -> None:
        """Výchozí je první jazyk seznamu; texty v JSON a chybějící seznam jsou nález."""
        seznam = {"src/data/jazyky.ts": "export const LOCALES = ['en', 'cs'] as const;"}
        self.nalez(seznam, "chybí texty výchozího jazyka v src/data/en/", "--vse")
        self.nalez({"src/data/cs/a.json": "{}"}, "patří do souboru .ts", "--vse")
        bez = {"src/data/jazyky.ts": "export const JINE = 1;"}
        self.assertEqual(spust(bez, "--vse")[0], 0)

    def test_bez_kodu(self) -> None:
        """Projekt bez šablon v `src/` je NOT TESTED, ne PASS."""
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp, "init", "-q")
            beh = subprocess.run([BASH, str(SKRIPT), tmp], capture_output=True, check=False)
            self.assertEqual(beh.returncode, 2)


if __name__ == "__main__":
    unittest.main()
