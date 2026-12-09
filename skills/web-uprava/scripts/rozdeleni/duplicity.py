"""Pravidla CSS doručená z více zdrojů: stejný styl se stahuje vícekrát.

Zdroj je soubor CSS (sdílí se mezi stránkami, prohlížeč ho má v mezipaměti),
nebo <style> v konkrétní stránce (každá stránka ho stahuje znovu). Stejné
pravidlo ve dvou zdrojích je duplicita: patří do jednoho sdíleného souboru.
"""

from __future__ import annotations

from collections import defaultdict

from .css import pravidla
from .stranka import Stranka


class Duplicity:
    """Sbírá pravidla ze všech stránek a pamatuje si, z kolika zdrojů přišla."""

    def __init__(self) -> None:
        self._zdroje: dict[str, set[str]] = defaultdict(set)
        self._bajtu: dict[str, int] = {}

    def pridej(self, stranka: Stranka, nazev: str) -> None:
        """Přidá pravidla stránky; <style> stránky je vlastní zdroj s jejím názvem."""
        for zdroj, klic, bajtu in pravidla(stranka):
            self._zdroje[klic].add(
                f"{nazev} {zdroj}" if zdroj.startswith("<") else zdroj
            )
            self._bajtu[klic] = bajtu

    def nalezy(self) -> list[tuple[str, int, int]]:
        """(pravidlo, počet zdrojů, bajtů navíc) od největšího plýtvání."""
        out = [
            (k, len(z), self._bajtu[k] * (len(z) - 1))
            for k, z in self._zdroje.items()
            if len(z) > 1
        ]
        return sorted(out, key=lambda x: -x[2])
