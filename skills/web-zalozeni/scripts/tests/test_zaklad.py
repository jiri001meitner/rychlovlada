"""Testy pro `kontrola_zakladu.py`."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "kontrola_zakladu.py"
VERIFY = " && ".join(
    f"npm run check:{k}"
    for k in ("zaklad", "sitemap", "medii", "otisky", "rozdeleni", "axe", "pisma", "ctecka", "texty")
)
VERIFY_ZAHLAVI = json.dumps({"scripts": {"verify": VERIFY.replace("check:pisma", "check:zahlavi")}})
PISMA = "- Určená písma: Archivo\n"
SOUBORY = {
    "brand/brand-guidelines.md": "# Značka",
    "brand/tokens.json": '{"name": "Web"}',
    "brand/logo/symbol.svg": "<svg></svg>",
    "brand/fonts/font.woff2": "data",
    "brand/fonts/OFL.txt": "SIL OFL",
    "src/data/brand.test.ts": "import t from '../../brand/tokens.json';",
    "AGENTS.md": "- Analytika: vlastní Matomo\n  bez cookies\n" + PISMA,
    "package.json": json.dumps({"scripts": {"verify": VERIFY}}),
    ".github/workflows/oznamit.yml": "on:\n  workflow_dispatch:\n# indexnow\n",
    "scripts/vydat.sh": "gh workflow run oznamit.yml\n",
    "dist/index.html": "<title>Web</title>",
    "dist/zasady-ochrany/index.html": "<title>Zásady</title> Matomo měří návštěvnost",
    "dist/a.js": "window._paq=[];load('m.js')",
}


def spust(zmeny: dict[str, str | None], *volby: str) -> tuple[int, str]:
    """Pustí kontrolu nad vzorovým webem se změnami (None = soubor chybí)."""
    with tempfile.TemporaryDirectory() as tmp:
        for jmeno, obsah in {**SOUBORY, **zmeny}.items():
            if obsah is not None:
                cil = Path(tmp, jmeno)
                cil.parent.mkdir(parents=True, exist_ok=True)
                cil.write_text(obsah, encoding="utf-8")
        beh = subprocess.run(
            [sys.executable, "-I", str(SKRIPT), tmp, *volby],
            capture_output=True,
            text=True,
            check=False,
        )
        return beh.returncode, beh.stdout + beh.stderr


class TestZaklad(unittest.TestCase):
    """Každé vynechání musí kontrola nahlásit."""

    def test_uplny_web_projde(self) -> None:
        """Nový web bez starých adres nemá nález."""
        kod, vystup = spust({})
        self.assertEqual(kod, 0, vystup)

    def test_vynechane_veci(self) -> None:
        """Jedna chybějící věc = jeden popsaný nález."""
        for zmeny, hlaska in (
            ({"brand/brand-guidelines.md": None}, "brand/brand-guidelines.md"),
            ({"AGENTS.md": "- Analytika: NONE\n" + PISMA, "dist/a.js": ""}, "web se neměří"),
            ({"AGENTS.md": "- Analytika: UNKNOWN\n" + PISMA}, "web se měří, ale fakt"),
            ({"AGENTS.md": "# nic\n" + PISMA}, "neuvádí fakt"),
            ({"package.json": "{}"}, "check:zaklad"),
            ({"scripts/vydat.sh": "# gh workflow run oznamit.yml\n"}, "jen ručně"),
            ({".github/workflows/oznamit.yml": None}, "chybí workflow"),
            ({"dist/zasady-ochrany/index.html": None}, "chybí stránka zásad"),
            (
                {"dist/zasady-ochrany/index.html": "Matomo. Když návštěvníci přidají komentář"},
                "převzaté z WordPressu",
            ),
            ({"dist/zasady-ochrany/index.html": "Nic"}, "zásady to neuvádějí"),
            ({"dist/index.html": "<title>Text&hellip;</title>"}, "uříznutý titulek"),
            ({"dist/index.html": '<a href="https://b.cz/">b</a>'}, "bez nového panelu"),
        ):
            with self.subTest(hlaska=hlaska):
                kod, vystup = spust(zmeny)
                self.assertEqual(kod, 1, vystup)
                self.assertIn(hlaska, vystup)
                self.assertIn("nálezů 1)", vystup)

    def test_popreni_gravataru_projde(self) -> None:
        """Věta, že web Gravatar nepoužívá, není text z WordPressu."""
        zasady = "Matomo. Nevyužíváme Google AdSense, Gravatar ani Akismet."
        kod, vystup = spust({"dist/zasady-ochrany/index.html": zasady})
        self.assertEqual(kod, 0, vystup)

    def test_zasady_na_pravni_strance(self) -> None:
        """Zásady smí být i na stránce `/cs/legal/`; galerie zábradlí zásady nejsou."""
        zmeny: dict[str, str | None] = {"dist/zasady-ochrany/index.html": None}
        zmeny["dist/project/ochranne-zabradli/index.html"] = "Zábradlí"
        self.assertIn("chybí stránka zásad", spust(zmeny)[1])
        zmeny["dist/cs/legal/index.html"] = "Měření návštěvnosti"
        kod, vystup = spust(zmeny)
        self.assertEqual(kod, 0, vystup)

    def test_axe_v_playwrightu(self) -> None:
        """Axe smí běžet i v e2e testech, pokud je `verify` spouští."""
        verify = VERIFY.replace("check:axe", "test:e2e")
        balik = json.dumps({"scripts": {"verify": verify}})
        kod, vystup = spust({"package.json": balik})
        self.assertIn("check:axe", vystup)
        kod, vystup = spust(
            {"package.json": balik, "e2e/a.spec.ts": "import A from '@axe-core/playwright';"}
        )
        self.assertEqual(kod, 0, vystup)

    def test_vlastni_pisma(self) -> None:
        """Bez vlastních písem a bez jejich kontroly při nasazení web neprojde."""
        fakt = "- Analytika: Matomo\n"
        for zmeny, hlaska in (
            ({"AGENTS.md": fakt}, "Určená písma"),
            ({"AGENTS.md": fakt + "- Určená písma: NONE (jen systémová)\n"}, "Určená písma"),
            ({"package.json": VERIFY_ZAHLAVI}, "check:pisma"),
            ({"scripts/nasadit.sh": "npm run build\n# npm run check:pisma\n"}, "nasadit.sh"),
        ):
            with self.subTest(hlaska=hlaska, zmeny=zmeny):
                kod, vystup = spust(zmeny)
                self.assertEqual(kod, 1, vystup)
                self.assertIn(hlaska, vystup)
        kod, vystup = spust({"AGENTS.md": fakt + "- Určená písma: `Alegreya` (titulky)\n"})
        self.assertEqual(kod, 0, vystup)
        for krok in ("check:pisma", "verify"):
            kod, vystup = spust({"scripts/nasadit.sh": f"npm run {krok}\n"})
            self.assertEqual(kod, 0, vystup)

    def test_mezipamet_obrazku(self) -> None:
        """Nasazení na test ověří blikání a stránka nemá obrázek bez otisku."""
        nasazeni = "npm run verify\nprepnout_odkaz test x\n"
        _, vystup = spust({"scripts/nasadit.sh": nasazeni})
        self.assertIn("spust_mezipamet.sh", vystup)
        kod, vystup = spust({"scripts/nasadit.sh": nasazeni + "bash spust_mezipamet.sh\n"})
        self.assertEqual(kod, 0, vystup)
        _, vystup = spust({"dist/a.webp": "x", "dist/index.html": '<img src="/a.webp">'})
        self.assertIn("bez platného otisku", vystup)

    def test_texty_mimo_kod(self) -> None:
        """Kontrola textů musí hlídat celý web."""
        prikaz = "bash skills/web-uprava/scripts/texty/spust_texty.sh ."

        def balik(volba: str) -> str:
            return json.dumps({"scripts": {"verify": VERIFY, "check:texty": prikaz + volba}})

        self.assertEqual(spust({"package.json": balik(" --vse")})[0], 0)
        kod, vystup = spust({"package.json": balik("")})
        self.assertEqual(kod, 1, vystup)
        self.assertIn("check:texty nemá --vse", vystup)

    def test_nemerit_smi_jen_uzivatel(self) -> None:
        """NONE se zapsaným rozhodnutím uživatele projde."""
        kod, vystup = spust(
            {"AGENTS.md": "- Analytika: NONE (rozhodl uživatel 1. 1. 2027)\n" + PISMA}
        )
        self.assertEqual(kod, 0, vystup)

    def test_migrace(self) -> None:
        """Migrovaný web musí mít paritu a staré obrázky."""
        kod, vystup = spust({}, "--migrace")
        self.assertEqual(kod, 1)
        self.assertIn("check:parita", vystup)
        self.assertIn("chybí src/data/wp_expected_urls.json", vystup)
        _, vystup = spust({"src/data/wp_expected_urls.json": '["/a/"]'})
        self.assertIn("neobsahuje staré obrázky", vystup)

    def test_bez_sestaveni(self) -> None:
        """Bez dist/ je výsledek NOT TESTED, ne PASS."""
        self.assertEqual(spust({"dist/index.html": None})[0], 2)


if __name__ == "__main__":
    unittest.main()
