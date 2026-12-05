#!/usr/bin/env python3
"""Kontrola llms.txt, llms-full.txt a otevřenosti robotům AI v sestaveném webu.

Pravidla jsou ve standardu ai-citelnost.md. Kontroluje:
- formát llms.txt (llmstxt.org v2.1 a naše upřesnění), velikost pod 10 kB,
- odkazy: jen na origin webu, na existující stránku a na URL ze sitemap,
- llms-full.txt: stejný nadpis a shrnutí, blok pro každou hlavní stránku,
- oba soubory: UTF-8 bez BOM, LF, bez nedělitelných mezer a bez strojových
  zápisů Schema.org v textu (otevírací doba „Mo-Fr 08:00-17:00“),
- robots.txt: roboti AI (roboti_ai.json) smějí na každou hlavní stránku i na oba soubory,
- žádná stránka nemá `noai` / `noimageai` v meta robots.

    python3 -I skills/web-uprava/scripts/kontrola_llms.py dist [--staging]

--staging: build pro staging, jehož robots.txt záměrně zakazuje vše; kontrola
robotů se přeskočí a hlásí NOT TESTED (proveď ji nad produkčním buildem).

Návratový kód 1 při porušení. Jen standardní knihovna.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.robotparser import RobotFileParser

sys.path.insert(0, str(Path(__file__).resolve().parent))

from llms_soubory import LlmsTxt, hlavni_odkazy, origin, rozeber, soubor_pro_url

# Seznam robotů AI s datem ověření; aktualizuje ho měsíční kontrola zdrojů
# (skill revize-standardu-webu, zdroje_stav.py).
_ROBOTI = json.loads((Path(__file__).resolve().parent / "roboti_ai.json").read_text("utf-8"))
ROBOTI_AI: tuple[str, ...] = tuple(_ROBOTI["roboti"])
TOKENY_AI: tuple[str, ...] = tuple(_ROBOTI["tokeny"])
# Otevírací doba ve tvaru Schema.org („Mo-Fr 08:00-17:00“) patří do JSON-LD, ne do textu.
STROJOVE = re.compile(r"\b(?:Mo|Tu|We|Th|Fr|Sa|Su)(?:[-,](?:Mo|Tu|We|Th|Fr|Sa|Su))*"
                      r"\s+\d{2}:\d{2}-\d{2}:\d{2}\b")
NEVIDITELNE = re.compile("[\u00a0\u202f\u2007\u200b\u2060\ufeff]")
NOAI = re.compile(r"<meta\b[^>]*name=[\"']?robots[\"']?[^>]*content=[\"'][^\"']*\bnoai|"
                  r"<meta\b[^>]*content=[\"'][^\"']*\bnoai[^>]*name=[\"']?robots", re.IGNORECASE)


def precti(soubor: Path, chyby: list[str]) -> str:
    """Obsah souboru; porušení kódování a mezer zapíše do chyb."""
    data = soubor.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        chyby.append(f"{soubor.name}: není v UTF-8")
        return ""
    if NEVIDITELNE.search(text.lstrip("\ufeff")):
        chyby.append(f"{soubor.name}: obsahuje nedělitelné nebo neviditelné mezery")
    chyby += [f"{soubor.name}: strojový zápis Schema.org v textu: {m.group(0)}"
              for m in STROJOVE.finditer(text)]
    return text


def kontrola_odkazu(dist: Path, llms: LlmsTxt, web: str, chyby: list[str]) -> None:
    """Odkazy vedou na origin webu, na existující stránku a na URL ze sitemap."""
    sitemap = set()
    for mapa in dist.glob("sitemap*.xml"):
        sitemap |= set(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", mapa.read_text("utf-8")))
    for oddil in llms.oddily:
        for _, url in oddil.odkazy:
            if origin(url) != web:
                chyby.append(f"llms.txt: {url} nevede na origin webu {web}")
            elif soubor_pro_url(dist, url) is None:
                chyby.append(f"llms.txt: {url} v sestaveném webu neexistuje (nebude 200)")
            elif sitemap and url not in sitemap and not url.endswith(".txt"):
                chyby.append(f"llms.txt: {url} není v sitemap (kanonická, indexovatelná URL)")


def kontrola_full(dist: Path, llms: LlmsTxt, chyby: list[str]) -> None:
    """llms-full.txt má nadpis, shrnutí a blok s URL každé hlavní stránky."""
    soubor = dist / "llms-full.txt"
    if not soubor.is_file():
        chyby.append("llms-full.txt chybí (skills/web-uprava/scripts/llms_full.py po buildu)")
        return
    text = precti(soubor, chyby)
    if not text.startswith(f"# {llms.nadpis}\n\n> {llms.shrnuti}\n"):
        chyby.append("llms-full.txt: nezačíná stejným nadpisem a shrnutím jako llms.txt")
    for _, url in hlavni_odkazy(llms):
        if f"\nURL: {url}\n" not in text:
            chyby.append(f"llms-full.txt: chybí blok stránky {url}")


def kontrola_robotu(dist: Path, adresy: list[str], chyby: list[str]) -> None:
    """Roboti AI mají přístup ke každé adrese; žádná stránka nemá noai."""
    robots = dist / "robots.txt"
    if not robots.is_file():
        chyby.append("robots.txt chybí")
    else:
        text = robots.read_text("utf-8")
        chyby += [f"robots.txt: preference proti AI {tok}" for tok in TOKENY_AI if tok in text]
        parser = RobotFileParser()
        parser.parse(text.splitlines())
        for robot in ROBOTI_AI:
            zakazane = [u for u in adresy if not parser.can_fetch(robot, u)]
            if zakazane:
                chyby.append(f"robots.txt: {robot} nesmí na {', '.join(zakazane)}")
    for stranka in sorted(dist.rglob("*.html")):
        if NOAI.search(stranka.read_text("utf-8", errors="replace")):
            chyby.append(f"{stranka.relative_to(dist)}: meta robots obsahuje noai")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář sestaveného webu")
    parser.add_argument("--staging", action="store_true",
                        help="neprodukční build: kontrola robots.txt se přeskočí (NOT TESTED)")
    args = parser.parse_args()
    dist: Path = args.dist
    chyby: list[str] = []
    soubor = dist / "llms.txt"
    if not soubor.is_file():
        print("kontrola_llms: FAIL llms.txt chybí v sestaveném webu", file=sys.stderr)
        return 1
    text = precti(soubor, chyby)
    llms = rozeber(text)
    chyby += [f"llms.txt: {c}" for c in llms.chyby]
    if len(text.encode()) > 10_000:
        print(f"kontrola_llms: varování: llms.txt má {len(text.encode())} B (MĚL BY < 10 kB)")
    odkazy = hlavni_odkazy(llms)
    if odkazy:
        web = origin(odkazy[0][1])
        kontrola_odkazu(dist, llms, web, chyby)
        kontrola_full(dist, llms, chyby)
        adresy = [u for _, u in odkazy] + [f"{web}/llms.txt", f"{web}/llms-full.txt"]
        if args.staging:
            print("kontrola_llms: NOT TESTED robots.txt (staging build), ověř nad produkčním")
        else:
            kontrola_robotu(dist, adresy, chyby)
    for chyba in chyby:
        print(f"kontrola_llms: FAIL {chyba}", file=sys.stderr)
    if not chyby:
        print(f"kontrola_llms: PASS (hlavní stránky: {len(odkazy)})")
    return 1 if chyby else 0


if __name__ == "__main__":
    sys.exit(main())
