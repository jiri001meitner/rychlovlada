#!/usr/bin/env python3
"""Vytvoří llms-full.txt ze sestaveného webu podle jeho llms.txt.

Standard ai-citelnost.md: stejný nadpis a shrnutí jako llms.txt, pak pro
každou stránku z oddílů H2 (kromě `## Optional`) blok `## Nadpis`, řádek
`URL:` a obsah prvku main jako Markdown. Spouští se po buildu a před
kompresí:

    python3 -I skills/web-uprava/scripts/llms_full.py dist

Odkazy mimo origin webu (první odkaz v llms.txt) se přeskočí. Chybí-li
stránka v sestaveném webu, skript skončí chybou. Jen standardní knihovna.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from html_markdown import preved
from llms_soubory import hlavni_odkazy, origin, rozeber, soubor_pro_url


def sestav(dist: Path) -> tuple[str, list[str]]:
    """Vrátí (obsah llms-full.txt, seznam chyb)."""
    llms_cesta = dist / "llms.txt"
    if not llms_cesta.is_file():
        return "", [f"{llms_cesta} neexistuje; llms.txt musí vzniknout při buildu dřív"]
    llms = rozeber(llms_cesta.read_text(encoding="utf-8"))
    odkazy = hlavni_odkazy(llms)
    if not odkazy:
        return "", ["llms.txt nemá v oddílech H2 žádný odkaz"]
    web = origin(odkazy[0][1])
    casti = [f"# {llms.nadpis}", "", f"> {llms.shrnuti}"]
    chyby: list[str] = []
    for nazev, url in odkazy:
        if origin(url) != web:
            continue
        soubor = soubor_pro_url(dist, url)
        if soubor is None:
            chyby.append(f"{url}: v {dist} chybí stránka")
            continue
        nadpis, obsah = preved(soubor.read_text(encoding="utf-8"), url)
        casti += ["", f"## {nadpis or nazev}", "", f"URL: {url}"]
        if obsah:
            casti += ["", obsah]
    return "\n".join(casti) + "\n", chyby


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář sestaveného webu s llms.txt")
    parser.add_argument("--out", type=Path, help="výstup (výchozí DIST/llms-full.txt)")
    args = parser.parse_args()
    obsah, chyby = sestav(args.dist)
    for chyba in chyby:
        print(f"llms_full: {chyba}", file=sys.stderr)
    if chyby:
        return 1
    vystup = args.out or args.dist / "llms-full.txt"
    vystup.write_text(obsah, encoding="utf-8", newline="\n")
    print(f"llms_full: {vystup} ({len(obsah.encode())} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
