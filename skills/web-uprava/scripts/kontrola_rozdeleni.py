#!/usr/bin/env python3
"""Stránka načítá jen CSS a JS, které používá (architektura-a-vykon.md, Vykreslování a JavaScript).

    python3 kontrola_rozdeleni.py dist [--ignore 'REGEX'] …

Projde každé HTML v sestaveném webu, načte jeho styly (<link>, <style>)
a skripty (<script src>, <script> a jejich importy včetně `import('…')`) a nahlásí:

- pravidlo CSS, jehož selektor nemůže nic vybrat na žádné stránce téže
  šablony (třída, id ani atribut není v HTML, ve vazbě Vue nebo Alpine
  `:class`/`v-bind:`/`x-bind:`, ani ve skriptech stránek;
  šablona = stránky se stejnými styly a skripty),
- pravidlo CSS doručené z více zdrojů (dva soubory, nebo <style> vložený
  do více stránek): stahuje se vícekrát, patří do jednoho sdíleného souboru,
- skript, který hledá prvek (querySelector, getElementById, closest …),
  jenž není na žádné stránce téže šablony.

Obojí znamená, že styl nebo skript patří ke komponentě, ne do společného
souboru. Každá šablona se vypíše jednou se seznamem stránek. --ignore (regulární
výraz na selektor pravidla CSS i dotazu skriptu) jen pro stav, který statická
analýza nevidí (prvek vytvořený z odpovědi API), s důvodem v projektu. Kód 1 = nález, 0 = vše v pořádku.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rozdeleni.css import nepouzite
from rozdeleni.duplicity import Duplicity
from rozdeleni.js import zbytecne
from rozdeleni.stranka import Stranka, nacti

Nalez = tuple[tuple[tuple[str, str, int], ...], tuple[tuple[str, tuple[str, ...]], ...]]


def sablona(s: Stranka) -> tuple[str, ...]:
    """Otisk šablony: stránky se stejnými styly a skripty skládají tytéž komponenty.

    Sestavení přiděluje CSS a JS podle šablony (importů), ne podle dat, takže
    nevyužitost se posuzuje za celou šablonu: pravidlo podmíněné části
    (zástupná fotka, varianta nadpisu) stačí, když ho použije jedna stránka."""
    return tuple(
        sorted(
            z if not z.startswith("<") else hashlib.sha256(t.encode()).hexdigest()
            for z, t in s.styly
        )
        + sorted(z for z, _ in s.skripty if not z.startswith("<"))
    )


def projdi(
    dist: Path, stranky: list[Path], ignore: list[re.Pattern[str]]
) -> tuple[dict[Nalez, list[str]], Duplicity]:
    """Nálezy po šablonách (průnik nálezů jejích stránek) a sběr duplicit."""
    skupiny: dict[tuple[str, ...], list[tuple[str, Stranka]]] = defaultdict(list)
    dup = Duplicity()
    for cesta in stranky:
        s = nacti(dist, cesta)
        nazev = str(cesta.relative_to(dist))
        dup.pridej(s, nazev)
        skupiny[sablona(s)].append((nazev, s))
    nalezy: dict[Nalez, list[str]] = {}
    for clenove in skupiny.values():
        css_sady = [
            {x for x in nepouzite(s) if not any(r.search(x[1]) for r in ignore)}
            for _, s in clenove
        ]
        css = tuple(sorted(set.intersection(*css_sady)))
        js_sady = [
            {(z, x) for z, d in zbytecne(s) for x in d if not any(r.search(x) for r in ignore)}
            for _, s in clenove
        ]
        js_spolecne = set.intersection(*js_sady)
        js = tuple(
            (z, tuple(sorted(x for zz, x in js_spolecne if zz == z)))
            for z in sorted({z for z, _ in js_spolecne})
        )
        if css or js:
            nalezy[(css, js)] = [n for n, _ in clenove]
    return nalezy, dup


def vypis(nalezy: dict[Nalez, list[str]], dupl: list[tuple[str, int, int]]) -> None:
    """Jedna skupina na šablonu (stránky se stejným nálezem), pak duplicity."""
    for (css, js), seznam in nalezy.items():
        dalsich = f" a dalších {len(seznam) - 3}" if len(seznam) > 3 else ""
        print(f"\n== šablona, {len(seznam)} stránek: {', '.join(seznam[:3])}{dalsich}")
        if css:
            print(
                f"   CSS, které stránka nepoužije: {len(css)} pravidel, {sum(b for *_, b in css)} B"
            )
            for z, sel, _ in css:
                print(f"     {z}: {sel[:150]}")
        for z, d in js:
            print(f"   skript hledá, co na stránce není: {z}: {', '.join(d)[:200]}")
    if dupl:
        print(
            f"\n== CSS doručené vícekrát: {len(dupl)} pravidel, {sum(b for *_, b in dupl)} B navíc"
        )
        for k, n, b in dupl[:15]:
            print(f"   {n}× ({b} B navíc): {k[:150]}")


def main() -> int:
    """Vstupní bod: kód 1 při nálezu, 2 bez stránek."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("dist", type=Path)
    ap.add_argument(
        "--ignore", action="append", default=[], help="regulární výraz selektoru"
    )
    a = ap.parse_args()
    dist = a.dist.resolve()
    stranky = sorted(dist.rglob("*.html"))
    if not stranky:
        print(f"kontrola_rozdeleni: v {dist} není žádné HTML", file=sys.stderr)
        return 2
    nalezy, dup = projdi(dist, stranky, [re.compile(r) for r in a.ignore])
    dupl = dup.nalezy()
    vypis(nalezy, dupl)
    print(
        f"\nkontrola_rozdeleni: {len(stranky)} stránek, s nálezem {sum(map(len, nalezy.values()))},"
        f" duplicitních pravidel CSS {len(dupl)}"
    )
    return 1 if nalezy or dupl else 0


if __name__ == "__main__":
    sys.exit(main())
