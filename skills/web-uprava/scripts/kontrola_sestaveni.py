#!/usr/bin/env python3
"""Kontrola jediného sestavení (standard architektura-a-vykon.md, Sestavení a vydání).

Web se sestavuje jednou a ostrý web se jen přepne na vydání vyzkoušené na testu. Proto:

- jediný příkaz sestavení (`build`), žádný `build:prod` ani přepínání přes `SITE_URL`,
- ostrá adresa je jen v datech, konfigurace Astra ji odtud bere,
- i vydání na testu nese ostrou kanonickou adresu a jde indexovat (test chrání server),
- odkazy, obrázky, skripty a styly na vlastní web jsou bez domény, aby fungovaly na testu i na ostrém webu.

Použití: kontrola_sestaveni.py DIST   (projekt je adresář nad DIST, má-li package.json)
Návratový kód 1 = nález, 2 = chybí vstup.
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SESTAVENI = re.compile(r"\b(?:astro|jekyll|vite)\s+build\b")
PREPINAC = re.compile(r"\bSITE_URL\b")
# Řádek nastavující `site`, který má adresu zapsanou přímo nebo ji bere z prostředí.
ADRESA = re.compile(r"(?m)^(?!\s*(?://|\*)).*\bsite\b\s*(?::|=).*(?:https?://|process\.env)")
ZAKAZ = re.compile(r"(?im)^Disallow:\s*/\s*$")
ZDROJE = {"a": "href", "area": "href", "img": "src", "script": "src", "source": "src", "video": "src",
          "audio": "src", "iframe": "src", "form": "action"}
SOUBORY = {"stylesheet", "icon", "manifest", "preload", "modulepreload"}


class Stranka(HTMLParser):
    """Kanonická adresa, zákaz indexace a adresy zdrojů stránky."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.kanonicka = ""
        self.noindex = False
        self.adresy: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        vztah = set(a.get("rel", "").lower().split())
        if tag == "link" and "canonical" in vztah:
            self.kanonicka = a.get("href", "")
        elif tag == "link" and vztah & SOUBORY:
            self.adresy.append(a.get("href", ""))
        elif tag == "meta" and a.get("name", "").lower() == "robots":
            self.noindex = "noindex" in a.get("content", "").lower()
        elif tag in ZDROJE:
            self.adresy.append(a.get(ZDROJE[tag], ""))


def nacti(cesta: Path) -> str:
    """Obsah souboru, nebo prázdný řetězec, když neexistuje."""
    return cesta.read_text(encoding="utf-8", errors="replace") if cesta.is_file() else ""


def nalezy_projektu(koren: Path) -> list[str]:
    """Druhé sestavení nebo adresa mimo data."""
    vysledek = []
    skripty: dict[str, str] = json.loads(nacti(koren / "package.json") or "{}").get("scripts", {})
    for jmeno, prikaz in skripty.items():
        if jmeno != "build" and SESTAVENI.search(prikaz):
            vysledek.append(f"package.json: „{jmeno}“ je druhé sestavení, smí být jen „build“")
        if PREPINAC.search(prikaz):
            vysledek.append(f"package.json: „{jmeno}“ nastavuje adresu přes SITE_URL")
    for soubor in sorted(koren.glob("astro.config.*")):
        text = nacti(soubor)
        if PREPINAC.search(text) or ADRESA.search(text):
            vysledek.append(f"{soubor.name}: adresa webu patří jen do dat, konfigurace ji má odtud načíst")
    return vysledek


def nalezy_webu(dist: Path) -> list[str]:
    """Vydání nejde na ostrý web, nebo závisí na doméně."""
    uvod = Stranka()
    uvod.feed(nacti(dist / "index.html"))
    casti = urlsplit(uvod.kanonicka)
    if not casti.netloc:
        return ["index.html: chybí úplná kanonická adresa"]
    vysledek = []
    if uvod.noindex:
        vysledek.append("index.html: noindex, vydání nejde na ostrý web")
    if ZAKAZ.search(nacti(dist / "robots.txt")):
        vysledek.append("robots.txt zakazuje celý web, vydání nejde na ostrý web")
    for soubor in sorted(dist.rglob("*.html")):
        stranka = Stranka()
        stranka.feed(nacti(soubor))
        jmeno = soubor.relative_to(dist)
        kanonicka = urlsplit(stranka.kanonicka).netloc
        if kanonicka and kanonicka != casti.netloc:
            vysledek.append(f"{jmeno}: kanonická adresa na jiné doméně ({kanonicka})")
        vysledek += [f"{jmeno}: adresa vlastního webu i s doménou, zapiš ji od lomítka: {adresa}"
                     for adresa in stranka.adresy if urlsplit(adresa.strip()).netloc == casti.netloc]
    return vysledek


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not (Path(argv[0]) / "index.html").is_file():
        print(__doc__, file=sys.stderr)
        return 2
    dist = Path(argv[0]).resolve()
    nalezy = nalezy_projektu(dist.parent) + nalezy_webu(dist)
    for nalez in nalezy:
        print(f"FAIL {nalez}")
    print(f"kontrola_sestaveni: {'FAIL' if nalezy else 'PASS'} ({len(nalezy)} nálezů)")
    return 1 if nalezy else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
