#!/usr/bin/env python3
"""Zkontroluje povinné jádro značky v `brand/` a napojení kontroly `tokens.json`.

Standard: `knowledge/weby/standardy/znacka.md`. Používá ji `kontrola_zakladu.py`,
jde ji spustit i samostatně nad kořenem webu (bez potřeby `dist/`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PRIPONY_PISEM = {".woff2", ".ttf", ".otf"}
PRIPONY_TESTU = {".ts", ".js", ".mjs", ".cjs", ".py"}
VZOR_LICENCE = ("license", "licence", "ofl")
SKRIPTY_ZNACKY = ("check:brand", "check:znacka", "check:contrast")


def _text(cesta: Path) -> str:
    """Obsah souboru, nebo prázdný řetězec, když neexistuje."""
    return cesta.read_text(encoding="utf-8", errors="replace") if cesta.is_file() else ""


def _ma_kontrolu_tokenu(koren: Path) -> bool:
    """Existuje test nebo skript napojený na `brand/tokens.json`?"""
    balik = koren / "package.json"
    if balik.is_file():
        try:
            skripty = json.loads(_text(balik)).get("scripts", {})
        except json.JSONDecodeError:
            skripty = {}
        if any(k in skripty for k in SKRIPTY_ZNACKY):
            return True
    kandidati: list[Path] = []
    for slozka, vzor in (("src", "*.test.*"), ("e2e", "*"), ("brand/tools", "*")):
        cesta = koren / slozka
        if cesta.is_dir():
            kandidati.extend(cesta.rglob(vzor))
    return any(
        s.is_file() and s.suffix.lower() in PRIPONY_TESTU and "tokens.json" in _text(s)
        for s in kandidati
    )


def _kontrola_pisem(fonts: Path) -> list[str]:
    """Soubory písem a jejich licence v `brand/fonts/`."""
    if not fonts.is_dir():
        return ["chybí adresář brand/fonts/"]
    soubory = [s for s in fonts.rglob("*") if s.is_file()]
    nalezy: list[str] = []
    if not any(s.suffix.lower() in PRIPONY_PISEM for s in soubory):
        nalezy.append("brand/fonts/ neobsahuje žádné písmo (.woff2, .ttf, .otf)")
    if not any(any(k in s.name.lower() for k in VZOR_LICENCE) for s in soubory):
        nalezy.append("brand/fonts/ neobsahuje licenční soubor písma (LICENSE/OFL)")
    return nalezy


def nalezy(koren: Path) -> list[str]:
    """Nálezy v povinném jádru `brand/` podle standardu `znacka.md`."""
    brand = koren / "brand"
    vysledek: list[str] = []
    manual = brand / "brand-guidelines.md"
    if not manual.is_file() or not _text(manual).strip():
        vysledek.append("chybí nebo je prázdný brand/brand-guidelines.md")
    tokeny = brand / "tokens.json"
    if not tokeny.is_file():
        vysledek.append("chybí brand/tokens.json")
    else:
        try:
            data = json.loads(_text(tokeny))
        except json.JSONDecodeError as exc:
            vysledek.append(f"brand/tokens.json není platný JSON ({exc.msg})")
        else:
            if not isinstance(data, dict) or not data:
                vysledek.append("brand/tokens.json musí být neprázdný JSON objekt")
    logo = brand / "logo"
    if not logo.is_dir():
        vysledek.append("chybí adresář brand/logo/")
    elif not any(s.is_file() and s.suffix.lower() == ".svg" for s in logo.rglob("*")):
        vysledek.append("brand/logo/ neobsahuje žádné vektorové logo (.svg)")
    vysledek += _kontrola_pisem(brand / "fonts")
    if not _ma_kontrolu_tokenu(koren):
        vysledek.append("chybí automatický test nebo skript kontrolující brand/tokens.json")
    return vysledek


def main() -> int:
    """Vypíše nálezy; 0 = bez nálezu, 1 = nález, 2 = neexistující adresář."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("koren", type=Path, help="kořen projektu")
    args = parser.parse_args()
    koren = args.koren.expanduser().resolve()
    if not koren.is_dir():
        print(f"kontrola_znacky: NOT TESTED, neexistuje {koren}", file=sys.stderr)
        return 2
    chyby = nalezy(koren)
    for chyba in chyby:
        print(f"kontrola_znacky: FAIL {chyba}")
    print(f"kontrola_znacky: {'FAIL' if chyby else 'PASS'} ({koren.name}, nálezů {len(chyby)})")
    return 1 if chyby else 0


if __name__ == "__main__":
    sys.exit(main())
