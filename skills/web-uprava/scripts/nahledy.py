#!/usr/bin/env python3
"""Zmenšené náhledy snímků obrazovky pro prohlížení agentem.

Snímek se do kontextu modelu počítá podle počtu pixelů a zůstává tam do konce
session, takže ho každý další dotaz platí znovu. Celostránkový snímek 2415 px
stojí zhruba třikrát víc než jeho náhled široký 800 px, na kterém jsou chyby
rozvržení (přetečení, zalomení, kontrast ploch) vidět stejně. Plný snímek se
otevírá jen při podezření a jen ve výřezu.

Použití: nahledy.py ADRESÁŘ [ADRESÁŘ …] [--sirka 800]
Náhledy jdou do podadresáře `nahledy/` s původním názvem; vypíše jejich cesty.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from PIL import Image

SIRKA = 800


def nahled(snimek: pathlib.Path, sirka: int = SIRKA) -> pathlib.Path:
    """Uloží náhled snímku nejvýš `sirka` px široký a vrátí jeho cestu."""
    cil = snimek.parent / "nahledy" / snimek.name
    cil.parent.mkdir(exist_ok=True)
    with Image.open(snimek) as obr:
        if obr.width > sirka:
            obr = obr.resize(
                (sirka, round(obr.height * sirka / obr.width)), Image.Resampling.LANCZOS
            )
        obr.save(cil, optimize=True)
    return cil


def main(argv: list[str]) -> int:
    """Projde adresáře se snímky (bez již hotových náhledů)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("adresare", nargs="+", type=pathlib.Path)
    ap.add_argument("--sirka", type=int, default=SIRKA)
    args = ap.parse_args(argv)
    hotovo = 0
    for adresar in args.adresare:
        for snimek in sorted(adresar.rglob("*.png")):
            if "nahledy" in snimek.parts:
                continue
            print(nahled(snimek, args.sirka))
            hotovo += 1
    if not hotovo:
        print("žádné snímky *.png", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
