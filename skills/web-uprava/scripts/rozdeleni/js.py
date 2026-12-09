"""Skripty, které na stránce nenajdou žádný ze svých prvků."""

from __future__ import annotations

import re

from .selektory import muze_platit
from .stranka import Stranka

DOTAZ_RE = re.compile(
    r"""\.(querySelector(?:All)?|closest|matches)\(\s*(["'`])((?:\\.|(?!\2).)+?)\2"""
    r"""|\.getElementById\(\s*(["'`])([\w-]+)\4"""
    r"""|\.getElementsByClassName\(\s*(["'`])([\w -]+)\6"""
)


def dotazy(obsah: str) -> list[str]:
    """Selektory, na které se skript ptá (dotaz skládaný za běhu se vynechá)."""
    out = []
    for m in DOTAZ_RE.finditer(obsah):
        if m.group(3) and "${" not in m.group(3):
            out.append(m.group(3))
        elif m.group(5):
            out.append("#" + m.group(5))
        elif m.group(7):
            out.append("".join("." + t for t in m.group(7).split()))
    return out


def zbytecne(stranka: Stranka) -> list[tuple[str, list[str]]]:
    """(zdroj, dotazy) pro skripty, které hledají prvky, jež na stránce nejsou.

    Stačí jeden prvek: skript (nebo jeho část ve společném balíku) pak patří jen
    stránkám s tím prvkem. Prvky se hledají v HTML stránky; třídy, které
    skript sám přidává, se nepočítají (jinak by se „našel“ sám v sobě)."""
    out = []
    html = Stranka(stranka.cesta, stranka.tridy, stranka.idcka, stranka.atributy)
    for zdroj, obsah in stranka.skripty:
        chybi = sorted({s for s in dotazy(obsah) if not muze_platit(s, html)})
        if chybi:
            out.append((zdroj, chybi))
    return out
