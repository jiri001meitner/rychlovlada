"""Které třídy, id a atributy selektor potřebuje, aby mohl na stránce něco vybrat."""

from __future__ import annotations

import re

from .stranka import Stranka

ESC_RE = re.compile(r"\\([0-9a-fA-F]{1,6}\s?|.)")
TOKEN_RE = re.compile(r"([.#])((?:\\.|[\w-])+)|\[\s*((?:\\.|[\w-])+)")


def _odescapuj(s: str) -> str:
    def nahrad(m: re.Match[str]) -> str:
        g = m.group(1)
        return chr(int(g.strip(), 16)) if re.fullmatch(r"[0-9a-fA-F]{1,6}\s?", g) else g

    return ESC_RE.sub(nahrad, s)


def _bez_not(sel: str) -> str:
    """Obsah :not(…) nic nevyžaduje, vypustí se i s vnořenými závorkami."""
    out, i = [], 0
    while i < len(sel):
        if sel.startswith(":not(", i):
            hloubka, i = 1, i + 5
            while i < len(sel) and hloubka:
                hloubka += {"(": 1, ")": -1}.get(sel[i], 0)
                i += 1
            continue
        out.append(sel[i])
        i += 1
    return "".join(out)


def rozdel(seznam: str) -> list[str]:
    """Seznam selektorů podle čárek na nejvyšší úrovni."""
    casti: list[str] = []
    akt: list[str] = []
    hloubka = 0
    for z in seznam:
        hloubka += {"(": 1, "[": 1, ")": -1, "]": -1}.get(z, 0)
        if z == "," and hloubka == 0:
            casti.append("".join(akt).strip())
            akt = []
        else:
            akt.append(z)
    casti.append("".join(akt).strip())
    return [c for c in casti if c]


def pozadavky(sel: str) -> list[tuple[str, str]]:
    """Třídy (t), id (i) a atributy (a), které musí na stránce být."""
    sel = re.sub(r"""(["'])(?:\\.|(?!\1).)*\1""", '""', sel)  # hodnoty atributů
    out = []
    for m in TOKEN_RE.finditer(_bez_not(sel)):
        if m.group(3):
            out.append(("a", _odescapuj(m.group(3)).lower()))
        else:
            out.append(("t" if m.group(1) == "." else "i", _odescapuj(m.group(2))))
    return out


def muze_platit(sel: str, stranka: Stranka) -> bool:
    """Selektor může na stránce něco vybrat (vše, co vyžaduje, tam je)."""
    return all(stranka.zna(druh, nazev) for druh, nazev in pozadavky(sel))
