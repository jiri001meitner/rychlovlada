#!/usr/bin/env python3
"""Externí odkazy v sestaveném webu otevírá v novém panelu (`target="_blank"`).

Pouští se při sestavení, po `llms_full.py` a před kompresí. Čtečkám to řekne
skrytý popis na konci stránky (`aria-describedby`). `--kontrola` nic nemění
a odkazy bez nového panelu hlásí jako chybu.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ODKAZ = re.compile(r"""<a\s(?:"[^"]*"|'[^']*'|[^'">])*>""", re.IGNORECASE)
VYNECHAT = re.compile(
    r"(<!--.*?-->|<(script|style|textarea|template)\b.*?</\2\s*>)", re.IGNORECASE | re.DOTALL
)
KANONICKA = re.compile(r"<link\b[^>]*\brel=[\"']?canonical\b[^>]*>", re.IGNORECASE)
POPIS_ID = "novy-panel"
POPISY = {
    "cs": "Otevře se v novém panelu",
    "sk": "Otvorí sa na novej karte",
    "en": "Opens in a new tab",
    "de": "Öffnet in einem neuen Tab",
}


def atribut(tag: str, jmeno: str) -> str | None:
    """Hodnota atributu ve značce, nebo None."""
    nalez = re.search(rf"\s{jmeno}\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", tag, re.IGNORECASE)
    return html.unescape(nalez[1].strip("\"'")) if nalez else None


def nastavit(tag: str, jmeno: str, hodnota: str) -> str:
    """Značka s nastaveným atributem."""
    bez = re.sub(rf"\s{jmeno}\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", tag, flags=re.IGNORECASE)
    return f'{bez[:-1]} {jmeno}="{html.escape(hodnota)}">'


def hostitel(adresa: str) -> str:
    """Hostitel adresy bez `www.`; u místní adresy prázdný."""
    casti = urlsplit(adresa.strip())
    if casti.scheme.lower() not in ("", "http", "https"):
        return ""
    return (casti.hostname or "").removeprefix("www.")


def vlastni_hostitel(dist: Path) -> str:
    """Hostitel webu podle kanonické adresy úvodní stránky."""
    uvod = dist / "index.html"
    znacka = KANONICKA.search(uvod.read_text(encoding="utf-8")) if uvod.is_file() else None
    return hostitel(atribut(znacka[0], "href") or "") if znacka else ""


def je_externi(tag: str, vlastni: str) -> bool:
    """Vede odkaz na jiný web?"""
    return hostitel(atribut(tag, "href") or "") not in ("", vlastni)


def nalezy(dist: Path) -> list[str]:
    """Externí odkazy, které se neotevřou v novém panelu."""
    vlastni, seznam = vlastni_hostitel(dist), []
    for soubor in sorted(dist.rglob("*.html")):
        obsah = VYNECHAT.sub("", soubor.read_text(encoding="utf-8", errors="replace"))
        chybne = [
            atribut(t, "href")
            for t in ODKAZ.findall(obsah)
            if je_externi(t, vlastni) and atribut(t, "target") != "_blank"
        ]
        if chybne:
            jmeno = soubor.relative_to(dist)
            seznam.append(
                f"{jmeno}: externí odkaz bez nového panelu ({len(chybne)}x), např. {chybne[0]}"
            )
    return seznam


def upravit_odkaz(tag: str) -> str:
    """Odkaz do nového panelu s popisem pro čtečky."""
    rel = (atribut(tag, "rel") or "").split()
    tag = nastavit(tag, "target", "_blank")
    tag = nastavit(tag, "rel", " ".join(rel if "noopener" in rel else [*rel, "noopener"]))
    popis = (atribut(tag, "aria-describedby") or "").split()
    return nastavit(tag, "aria-describedby", " ".join(dict.fromkeys([*popis, POPIS_ID])))


def upravit_stranku(obsah: str, vlastni: str) -> tuple[str, int]:
    """Stránka s upravenými odkazy a jejich počet."""
    pocet = 0

    def zmena(nalez: re.Match[str]) -> str:
        nonlocal pocet
        if not je_externi(nalez[0], vlastni):
            return nalez[0]
        pocet += 1
        return upravit_odkaz(nalez[0])

    casti, konec = [], 0
    for blok in VYNECHAT.finditer(obsah):
        casti += [ODKAZ.sub(zmena, obsah[konec : blok.start()]), blok[0]]
        konec = blok.end()
    vysledek = "".join([*casti, ODKAZ.sub(zmena, obsah[konec:])])
    if pocet and f'id="{POPIS_ID}"' not in vysledek:
        koren = re.search(r"<html\b[^>]*>", vysledek, re.IGNORECASE)
        jazyk = ((atribut(koren[0], "lang") if koren else None) or "cs").split("-")[0]
        popis = f'<span id="{POPIS_ID}" hidden>{POPISY.get(jazyk, POPISY["en"])}</span>'
        pred, telo, za = vysledek.rpartition("</body>")
        vysledek = f"{pred}{popis}{telo}{za}" if telo else vysledek + popis
    return vysledek, pocet


def main() -> int:
    """Upraví web, nebo ho jen zkontroluje; 1 = nález, 2 = chybí vstup."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář se sestaveným webem")
    parser.add_argument("--kontrola", action="store_true", help="jen zkontrolovat")
    args = parser.parse_args()
    vlastni = vlastni_hostitel(args.dist)
    if not vlastni:
        print("externi_odkazy: index.html chybí nebo nemá kanonickou adresu", file=sys.stderr)
        return 2
    if args.kontrola:
        chyby = nalezy(args.dist)
        for chyba in chyby:
            print(f"externi_odkazy: FAIL {chyba}")
        print(f"externi_odkazy: {'FAIL' if chyby else 'PASS'}")
        return 1 if chyby else 0
    celkem = 0
    for soubor in sorted(args.dist.rglob("*.html")):
        obsah = soubor.read_text(encoding="utf-8")
        novy, pocet = upravit_stranku(obsah, vlastni)
        celkem += pocet
        if novy != obsah:
            soubor.write_text(novy, encoding="utf-8")
    print(f"externi_odkazy: {celkem} externích odkazů se otevře v novém panelu")
    return 0


if __name__ == "__main__":
    sys.exit(main())
