#!/usr/bin/env python3
"""Zkontroluje, co se u webu před vydáním zapomíná: značka, měření, zásady, oznámení vyhledávačům.

Web se starými adresami (`src/data/wp_expected_urls.json`, nebo volba `--migrace`)
projde i kontrolami skillu web-migrace.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web-uprava" / "scripts"))
import externi_odkazy  # pylint: disable=wrong-import-position
import kontrola_znacky  # pylint: disable=wrong-import-position
import otisky_medii  # pylint: disable=wrong-import-position

STARE_ADRESY = Path("src", "data", "wp_expected_urls.json")
KONTROLY = ("zaklad", "sitemap", "medii", "otisky", "rozdeleni", "axe", "pisma", "ctecka", "texty")
# Věty z výchozího textu WordPressu; samotné „Gravatar“ smí stát i ve větě „nepoužíváme“.
WP_ZASADY = re.compile(
    r"návštěvníci přidají komentář|zásady[^.]{0,40}služby Gravatar|nahráváte obrázky"
    r"|automattic\.com/privacy|when visitors leave comments",
    re.IGNORECASE,
)
ZASTUPNY = re.compile(r"\[Archivní obrázek: (?:externí archivní )?obrázek\]")


def text(cesta: Path) -> str:
    """Obsah souboru, nebo prázdný řetězec, když neexistuje."""
    return cesta.read_text(encoding="utf-8", errors="replace") if cesta.is_file() else ""


def kontrola_projektu(koren: Path, migrace: bool, meri: bool) -> list[str]:
    """Nálezy ve zdrojích projektu."""
    nalezy: list[str] = kontrola_znacky.nalezy(koren)
    fakta = re.search(r"^- Analytika[^\n]*(?:\n  [^\n]*)*", text(koren / "AGENTS.md"), re.MULTILINE)
    if not fakta:
        nalezy.append("AGENTS.md neuvádí fakt „Analytika“")
    elif not re.search("matomo", fakta[0], re.IGNORECASE) and "uživatel" not in fakta[0]:
        nalezy.append(
            "AGENTS.md: web se měří, ale fakt „Analytika“ to neuvádí"
            if meri
            else "AGENTS.md: web se neměří a není zapsáno, že tak rozhodl uživatel"
        )
    verify = json.loads(text(koren / "package.json") or "{}").get("scripts", {}).get("verify", "")
    if "test:e2e" in verify and any(
        "@axe-core/playwright" in text(s) for s in (koren / "e2e").glob("*.ts")
    ):
        verify += " check:axe"  # axe běží v testech Playwrightu
    chybi = [
        k
        for k in (*KONTROLY, *(("parita",) if migrace else ()))
        if not re.search(rf"check:{k}\b", verify)
    ]
    if chybi:
        nalezy.append("ve „verify“ chybí check:" + ", check:".join(chybi))
    nalezy += kontrola_pisem(koren) + kontrola_textu(koren) + kontrola_mezipameti(koren)
    return nalezy + (kontrola_adres(koren) if migrace else []) + kontrola_oznameni(koren)


def kontrola_pisem(koren: Path) -> list[str]:
    """Web má vlastní písma a bez jejich kontroly se nenasadí."""
    nalezy: list[str] = []
    vzor = r"^- Určená písma[^:\n]*:[\s`„\"]*(\w*)"
    fakt = re.search(vzor, text(koren / "AGENTS.md"), re.MULTILINE)
    if not fakt or fakt[1] in {"", "NONE", "NOT", "UNKNOWN"}:
        nalezy.append("AGENTS.md neuvádí „Určená písma“; každý text musí mít písmo ze souboru webu")
    nasazeni = koren / "scripts" / "nasadit.sh"
    prikazy = re.sub(r"(?m)^\s*#.*$", "", text(nasazeni))
    if nasazeni.is_file() and not re.search(r"npm run (?:verify|check:pisma)\b", prikazy):
        nalezy.append("scripts/nasadit.sh před nahráním nespouští npm run check:pisma")
    return nalezy


def kontrola_mezipameti(koren: Path) -> list[str]:
    """Blikání obrázků se musí ověřit i na nasazeném webu."""
    nasazeni = re.sub(r"(?m)^\s*#.*$", "", text(koren / "scripts" / "nasadit.sh"))
    if "prepnout_odkaz test" in nasazeni and "spust_mezipamet.sh" not in nasazeni:
        return ["scripts/nasadit.sh po přepnutí testu nespouští spust_mezipamet.sh"]
    return []


def kontrola_textu(koren: Path) -> list[str]:
    """Texty se hlídají na celém webu, ne jen v nových změnách."""
    skripty = json.loads(text(koren / "package.json") or "{}").get("scripts", {})
    prikaz = skripty.get("check:texty", "")
    # Chybějící krok hlásí kontrola „verify“.
    return ["check:texty nemá --vse"] if prikaz and "--vse" not in prikaz else []


def kontrola_adres(koren: Path) -> list[str]:
    """Web z WordPressu musí mít mezi hlídanými adresami i nahrané obrázky."""
    zdroj = text(koren / STARE_ADRESY)
    if not zdroj:
        return ["chybí src/data/wp_expected_urls.json se starými adresami"]
    if "/wp-content/uploads/" not in zdroj:
        return ["wp_expected_urls.json neobsahuje staré obrázky z /wp-content/uploads/"]
    return []


def kontrola_oznameni(koren: Path) -> list[str]:
    """Oznámení vyhledávačům se musí spouštět samo, ne jen ručně."""
    workflow = [text(w) for w in (koren / ".github" / "workflows").glob("*.y*ml")]
    oznamuje = [w for w in workflow if re.search(r"indexnow|oznamit", w, re.IGNORECASE)]
    if not oznamuje:
        return ["chybí workflow, které oznámí změny vyhledávačům"]
    if any(re.search(r"^  (?:push|workflow_run):", w, re.MULTILINE) for w in oznamuje):
        return []
    skripty = "".join(
        re.sub(r"(?m)^\s*#.*$", "", text(s)) for s in (koren / "scripts").glob("*.sh")
    )
    if re.search(r"gh workflow run \S*(?:oznam|notify|indexnow)", skripty, re.IGNORECASE):
        return []
    return ["oznámení vyhledávačům se spouští jen ručně, doplň ho do scripts/vydat.sh"]


def kontrola_stranek(dist: Path, meri: bool) -> list[str]:
    """Nálezy v sestavených stránkách."""
    nalezy: list[str] = []
    zasady = ""
    for soubor in sorted(dist.rglob("*.html")):
        obsah, jmeno = text(soubor), soubor.relative_to(dist)
        titulek = re.search(r"<title>(.*?)</title>", obsah, re.DOTALL)
        if titulek and "…" in html.unescape(titulek[1]):
            nalezy.append(f"{jmeno}: uříznutý titulek")
        if re.search(r'href="file:', obsah):
            nalezy.append(f"{jmeno}: odkaz file://")
        if ZASTUPNY.search(obsah):
            nalezy.append(f"{jmeno}: nic neříkající popisek chybějícího obrázku")
        if re.search(
            r"ochran[ay]-|zasady|soukromi|privacy|gdpr|\blegal\b", str(jmeno), re.IGNORECASE
        ):
            zasady += obsah
    if not zasady:
        return [*nalezy, "chybí stránka zásad ochrany osobních údajů"]
    if WP_ZASADY.search(zasady):
        nalezy.append("zásady jsou převzaté z WordPressu (komentáře, které web nemá)")
    if meri and not re.search("matomo|měř|návštěvnost|analyti", zasady, re.IGNORECASE):
        nalezy.append("web se měří, ale zásady to neuvádějí")
    return nalezy


def main() -> int:
    """Vypíše nálezy; 0 = bez nálezu, 1 = nález, 2 = chybí vstup."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("koren", type=Path, help="kořen projektu se sestaveným dist/")
    parser.add_argument("--migrace", action="store_true", help="web nahrazuje starší web")
    args = parser.parse_args()
    koren = args.koren.expanduser().resolve()
    dist = koren / "dist"
    if not (dist / "index.html").is_file():
        print(f"kontrola_zakladu: NOT TESTED, chybí sestavený web {dist}", file=sys.stderr)
        return 2
    meri = any("_paq" in text(s) for p in ("*.js", "*.html") for s in dist.rglob(p))
    migrace = args.migrace or (koren / STARE_ADRESY).is_file()
    nalezy = kontrola_projektu(koren, migrace, meri) + kontrola_stranek(dist, meri)
    nalezy += externi_odkazy.nalezy(dist) + otisky_medii.nalezy(dist)
    for nalez in nalezy:
        print(f"kontrola_zakladu: FAIL {nalez}")
    print(f"kontrola_zakladu: {'FAIL' if nalezy else 'PASS'} ({koren.name}, nálezů {len(nalezy)})")
    return 1 if nalezy else 0


if __name__ == "__main__":
    sys.exit(main())
