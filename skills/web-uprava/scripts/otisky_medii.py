#!/usr/bin/env python3
"""Obrázky sestaveného webu po obnovení stránky neprobliknou.

Dostanou v adrese otisk obsahu (`?v=…`), aby jim server směl dát trvalou
mezipaměť, a stránka s líným obrázkem dostane skript `obrazky_hned.ts`.
Pouští se při sestavení, po `llms_full.py` a před kompresí. Stálé adresy
(sdílení, sitemapa, přesměrování, JSON-LD, odkazy) zůstanou beze změny.
`--kontrola` nic nemění a chybějící nebo zastaralý otisk hlásí jako chybu.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
import sys
from collections.abc import Callable
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

ZNACKA = re.compile(
    r"""<(?:img|source|video|input|image|use|link|button|a|div|figure|li|span|section)\b"""
    r"""(?:"[^"]*"|'[^']*'|[^'">])*>""",
    re.IGNORECASE,
)
VYNECHAT = re.compile(
    r"(<!--.*?-->|<(script|style|textarea)\b.*?</\2\s*>)", re.IGNORECASE | re.DOTALL
)
ATRIBUT = re.compile(
    r"""(\s(src|srcset|imagesrcset|poster|href|xlink:href|data-[\w-]+)\s*=\s*)("[^"]*"|'[^']*')""",
    re.IGNORECASE,
)
OBRAZEK = re.compile(r"\.(?:avif|webp|svg|png|jpe?g|gif)$", re.IGNORECASE)
# Otisk už je v názvu: výstup Astra, nebo `nazev.<8 a více hexa znaků>.avif`.
V_NAZVU = re.compile(r"^/_astro/|\.[0-9a-f]{8,}\.\w+$")
PREDNACTENI = re.compile(r"\brel=[\"']?preload\b", re.IGNORECASE)
LINY = re.compile(r"<img\b[^>]*\bloading=[\"']?lazy\b", re.IGNORECASE)
HLAVA = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
SKRIPT = Path(__file__).resolve().parent / "obrazky_hned.ts"
SRCSET = re.compile(r"(^|,)(\s*)([^\s,]+)")


@cache
def otisk(soubor: Path) -> str:
    """Otisk obsahu souboru."""
    return hashlib.sha256(soubor.read_bytes()).hexdigest()[:8]


def s_otiskem(adresa: str, stranka: Path, dist: Path) -> str:
    """Adresa místního obrázku s otiskem; jiná adresa beze změny."""
    casti = urlsplit(adresa)
    if casti.scheme or casti.netloc or not OBRAZEK.search(casti.path) or V_NAZVU.search(casti.path):
        return adresa
    cesta = unquote(casti.path)
    soubor = dist / cesta.lstrip("/") if cesta.startswith("/") else stranka.parent / cesta
    if not soubor.is_file():
        return adresa  # chybějící soubor hlásí kontrola_medii.py
    fragment = f"#{casti.fragment}" if casti.fragment else ""
    return f"{casti.path}?v={otisk(soubor)}{fragment}"


def upravit_znacku(tag: str, zmena: Callable[[str], str]) -> str:
    """Značka, ve které má každá adresa obrázku otisk."""
    jmeno = re.match(r"<(\w+)", tag)
    prvek = jmeno[1].lower() if jmeno else ""

    def atribut(nalez: re.Match[str]) -> str:
        nazev, uvozovka = nalez[2].lower(), nalez[3][0]
        zobrazi = prvek in ("use", "image") or (prvek == "link" and PREDNACTENI.search(tag))
        if nazev in ("href", "xlink:href") and not zobrazi:
            return nalez[0]
        hodnota = html.unescape(nalez[3][1:-1])
        if nazev.endswith("srcset"):
            nova = SRCSET.sub(lambda m: f"{m[1]}{m[2]}{zmena(m[3])}", hodnota)
        else:
            nova = zmena(hodnota)
        if nova == hodnota:
            return nalez[0]
        return f"{nalez[1]}{uvozovka}{html.escape(nova)}{uvozovka}"

    return ATRIBUT.sub(atribut, tag)


def upravit_stranku(obsah: str, stranka: Path, dist: Path) -> tuple[str, list[str]]:
    """Stránka s otisky a seznam adres, které se změnily."""
    zmenene: list[str] = []

    def zmena(adresa: str) -> str:
        nova = s_otiskem(adresa, stranka, dist)
        if nova != adresa:
            zmenene.append(adresa)
        return nova

    def znacky(text: str) -> str:
        return ZNACKA.sub(lambda m: upravit_znacku(m[0], zmena), text)

    casti, konec = [], 0
    for blok in VYNECHAT.finditer(obsah):
        casti += [znacky(obsah[konec : blok.start()]), blok[0]]
        konec = blok.end()
    return "".join([*casti, znacky(obsah[konec:])]), zmenene


def adresa_skriptu() -> str:
    """Adresa skriptu s otiskem; `/_astro/` má na serveru trvalou mezipaměť."""
    return f"/_astro/obrazky-hned.{otisk(SKRIPT)}.js"


def potrebuje_skript(obsah: str) -> bool:
    """Má stránka líný obrázek a nemá skript?"""
    return bool(LINY.search(VYNECHAT.sub("", obsah))) and adresa_skriptu() not in obsah


def vlozit_skript(obsah: str) -> str:
    """Stránka se skriptem v hlavičce; musí běžet před prvním vykreslením."""
    znacka = f'<script src="{adresa_skriptu()}"></script>'
    meta = re.search(r"<meta\b[^>]*\bcharset\b[^>]*>", obsah, re.IGNORECASE)
    za = meta or HLAVA.search(obsah)
    return f"{obsah[: za.end()]}{znacka}{obsah[za.end() :]}" if za else obsah


def nalezy(dist: Path) -> list[str]:
    """Stránky s obrázky bez otisku, nebo s otiskem jiného obsahu."""
    seznam = []
    for stranka in sorted(dist.rglob("*.html")):
        obsah = stranka.read_text(encoding="utf-8", errors="replace")
        _, chybne = upravit_stranku(obsah, stranka, dist)
        if chybne:
            seznam.append(
                f"{stranka.relative_to(dist)}: obrázek bez platného otisku v adrese "
                f"({len(chybne)}x), např. {chybne[0]}; do build patří otisky_medii.py"
            )
        if potrebuje_skript(obsah):
            seznam.append(f"{stranka.relative_to(dist)}: líné obrázky bez skriptu obrazky-hned")
    return seznam


def main() -> int:
    """Upraví web, nebo ho jen zkontroluje; 1 = nález, 2 = chybí vstup."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář se sestaveným webem")
    parser.add_argument("--kontrola", action="store_true", help="jen zkontrolovat")
    args = parser.parse_args()
    if not (args.dist / "index.html").is_file():
        print(f"otisky_medii: chybí sestavený web {args.dist}", file=sys.stderr)
        return 2
    if args.kontrola:
        chyby = nalezy(args.dist)
        for chyba in chyby:
            print(f"otisky_medii: FAIL {chyba}")
        print(f"otisky_medii: {'FAIL' if chyby else 'PASS'}")
        return 1 if chyby else 0
    celkem = 0
    cil = args.dist / adresa_skriptu().lstrip("/")
    cil.parent.mkdir(exist_ok=True)
    # Soubor nemá žádné typové anotace, takže je to zároveň platný JavaScript.
    cil.write_bytes(SKRIPT.read_bytes())
    for stranka in sorted(args.dist.rglob("*.html")):
        obsah = stranka.read_text(encoding="utf-8")
        novy, zmenene = upravit_stranku(obsah, stranka, args.dist)
        celkem += len(zmenene)
        if potrebuje_skript(novy):
            novy = vlozit_skript(novy)
        if novy != obsah:
            stranka.write_text(novy, encoding="utf-8")
    print(f"otisky_medii: {celkem} adres obrázků dostalo otisk")
    return 0


if __name__ == "__main__":
    sys.exit(main())
