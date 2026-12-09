"""Pravidla CSS, která na stránce nemohou nic vybrat."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

import tinycss2

from .selektory import muze_platit, rozdel
from .stranka import Stranka

# Bloky s pravidly uvnitř; ostatní @-pravidla (font-face, keyframes, property, page) se nehodnotí.
S_PRAVIDLY = {
    "media",
    "layer",
    "supports",
    "container",
    "scope",
    "starting-style",
    "document",
}


def _pravidla(obsah: list[Any], vnoreno: str = "") -> Iterator[tuple[str, str, str]]:
    for r in obsah:
        if r.type == "qualified-rule":
            prelude = tinycss2.serialize(r.prelude).strip()
            yield prelude, vnoreno, tinycss2.serialize(r.content)
        elif (
            r.type == "at-rule"
            and r.lower_at_keyword in S_PRAVIDLY
            and r.content is not None
        ):
            hlava = f"@{r.lower_at_keyword} {tinycss2.serialize(r.prelude).strip()}"
            vnitrek = tinycss2.parse_rule_list(
                r.content, skip_comments=True, skip_whitespace=True
            )
            yield from _pravidla(vnitrek, f"{vnoreno}{hlava} › ")


CID_RE = re.compile(r"\[(data-astro-cid-[\w-]+)\]")


def _varianta(sel: str, stranka: Stranka) -> bool:
    """Pravidlo komponenty s izolovanými styly (Astro `data-astro-cid-…`), která je
    na stránce vykreslená: varianta podle dat (dlouhý nadpis, počet u štítku) patří
    ke komponentě, i když ji žádná stránka šablony zrovna nepoužije."""
    cid = CID_RE.findall(sel)
    return bool(cid) and all(stranka.zna("a", c) for c in cid)


def nepouzite(stranka: Stranka) -> list[tuple[str, str, int]]:
    """(zdroj, selektor, bajtů) pro každé pravidlo, jehož žádný selektor nemůže platit."""
    out = []
    for zdroj, text in stranka.styly:
        list_ = tinycss2.parse_stylesheet(
            text, skip_comments=True, skip_whitespace=True
        )
        for prelude, kontext, telo in _pravidla(list_):
            if prelude.startswith(("from", "to")) or prelude.endswith("%"):
                continue
            if not any(
                muze_platit(sel, stranka) or _varianta(sel, stranka)
                for sel in rozdel(prelude)
            ):
                out.append((zdroj, kontext + prelude, len(telo.encode())))
    return out


def pravidla(stranka: Stranka) -> Iterator[tuple[str, str, int]]:
    """(zdroj, klíč pravidla, bajtů) pro všechna pravidla stylů stránky (kontrola duplicit)."""
    for zdroj, text in stranka.styly:
        list_ = tinycss2.parse_stylesheet(
            text, skip_comments=True, skip_whitespace=True
        )
        for prelude, kontext, telo in _pravidla(list_):
            klic = kontext + prelude + "{" + " ".join(telo.split()) + "}"
            yield zdroj, klic, len(klic.encode())
