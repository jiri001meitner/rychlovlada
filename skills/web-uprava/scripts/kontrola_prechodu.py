#!/usr/bin/env python3
"""Kontrola přechodu mezi stránkami (standard architektura-a-vykon.md, Podpora prohlížečů a CSS).

Bez `@view-transition { navigation: auto; }` Firefox mezi stránkami na okamžik ukáže prázdné pozadí.
Probliknutí závisí na rychlosti a zátěži počítače, měření by kolísalo; proto se čte CSS každé stránky:

- pravidlo platí vždy, ne jen uvnitř `@media` (jinak problikává lidem s omezeným pohybem),
- při omezeném pohybu je přechod bez animace (`animation: none` u group, old i new).

Použití: kontrola_prechodu.py DIST   (sestavený web; stránky přesměrování se přeskočí)
Návratový kód 1 = nález, 2 = chybí vstup.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

CASTI = ("group", "old", "new")
PODMINKA = re.compile(r"@(?:media|container|supports)\b", re.IGNORECASE)
OMEZENY = re.compile(r"^@media\s*\(\s*prefers-reduced-motion\s*(?::\s*reduce\s*)?\)$", re.IGNORECASE)
AUTO = re.compile(r"\bnavigation\s*:\s*auto\b", re.IGNORECASE)
BEZ_ANIMACE = re.compile(r"(?:^|[;\s])animation(?:-name)?\s*:\s*none\b", re.IGNORECASE)


class Styly(HTMLParser):
    """Najde styly stránky (soubory i `<style>`) a pozná stránku přesměrování."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.soubory: list[str] = []
        self.vlozene: list[str] = []
        self.titulek = self.presmerovani = self._styl = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        pro_obrazovku = a.get("media", "all").strip().lower() in {"", "all", "screen"}
        if tag == "link" and "stylesheet" in a.get("rel", "").lower().split() and pro_obrazovku:
            self.soubory.append(a.get("href", ""))
        elif tag == "style":
            self._styl = pro_obrazovku
        elif tag == "title":
            self.titulek = True
        elif tag == "meta" and a.get("http-equiv", "").lower() == "refresh":
            self.presmerovani = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "style":
            self._styl = False

    def handle_data(self, data: str) -> None:
        if self._styl:
            self.vlozene.append(data)


def bloky(css: str) -> Iterator[tuple[tuple[str, ...], str]]:
    """Pro každý blok CSS vrátí hlavičky od vnější po vlastní a jeho obsah bez vnořených bloků."""
    zasobnik: list[list[str]] = [["", ""]]
    buffer = ""
    for cast in re.split(r"([{};])", re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)):
        if cast == "{":
            zasobnik.append([buffer.strip(), ""])
            buffer = ""
        elif cast == ";":
            zasobnik[-1][1] += buffer + ";"
            buffer = ""
        elif cast == "}":
            if len(zasobnik) > 1:
                yield tuple(h for h, _ in zasobnik[1:]), zasobnik[-1][1] + buffer
                zasobnik.pop()
            buffer = ""
        else:
            buffer += cast


def nalezy_css(css: str) -> list[str]:
    """Co stránce s tímto CSS chybí k přechodu bez probliknutí."""
    zapnuto = podminene = vypnuto = False
    bez_animace: set[str] = set()
    for hlavicky, obsah in bloky(css):
        podminky = [h for h in hlavicky[:-1] if PODMINKA.match(h)]
        if hlavicky[-1].lower() == "@view-transition":
            if not AUTO.search(obsah):
                vypnuto = True
            elif podminky:
                podminene = True
            else:
                zapnuto = True
        elif BEZ_ANIMACE.search(obsah) and all(OMEZENY.match(p) for p in podminky):
            bez_animace |= {c for c in CASTI if f"::view-transition-{c}(*)" in hlavicky[-1]}
    vysledek = []
    if vypnuto:
        vysledek.append("@view-transition přechod vypíná (chybí navigation: auto)")
    elif not zapnuto:
        vysledek.append("@view-transition platí jen za podmínky, musí platit vždy" if podminene
                        else "chybí @view-transition { navigation: auto; }")
    chybi = [c for c in CASTI if c not in bez_animace]
    if zapnuto and chybi:
        vysledek.append("při omezeném pohybu chybí animation: none pro "
                        + ", ".join(f"::view-transition-{c}(*)" for c in chybi))
    return vysledek


def nalezy(dist: Path) -> tuple[int, dict[str, list[str]]]:
    """Počet zkontrolovaných stránek a stránky podle nálezu."""
    stranky, podle_nalezu = 0, dict[str, list[str]]()
    hotove: dict[str, list[str]] = {}
    for soubor in sorted(dist.rglob("*.html")):
        styly = Styly()
        styly.feed(soubor.read_text(encoding="utf-8", errors="replace"))
        if styly.presmerovani or not styly.titulek:
            continue  # přesměrování a ověřovací soubory vyhledávačů
        stranky += 1
        css = "".join(styly.vlozene)
        for odkaz in styly.soubory:
            cesta = unquote(urlsplit(odkaz).path)
            zdroj = dist / cesta.lstrip("/") if cesta.startswith("/") else soubor.parent / cesta
            if zdroj.is_file():
                css += "\n" + zdroj.read_text(encoding="utf-8", errors="replace")
        if css not in hotove:
            hotove[css] = nalezy_css(css)
        for nalez in hotove[css]:
            podle_nalezu.setdefault(nalez, []).append(str(soubor.relative_to(dist)))
    return stranky, podle_nalezu


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print(__doc__, file=sys.stderr)
        return 2
    stranky, podle_nalezu = nalezy(Path(argv[0]))
    if not stranky:
        print("kontrola_prechodu: NOT TESTED, v adresáři není žádná stránka", file=sys.stderr)
        return 2
    for nalez, kde in podle_nalezu.items():
        print(f"FAIL {nalez} ({len(kde)} stránek, např. {', '.join(kde[:3])})")
    print(f"kontrola_prechodu: {'FAIL' if podle_nalezu else 'PASS'} ({stranky} stránek)")
    return 1 if podle_nalezu else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
