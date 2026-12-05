"""Třídy prvků HTML a vzory pro převod na Markdown (html_markdown.py)."""

from __future__ import annotations

import re

VYNECHAT = {"script", "style", "noscript", "template", "svg", "nav", "form", "button",
            "select", "textarea", "label", "picture", "video", "audio", "iframe",
            "canvas", "dialog", "object"}
PRAZDNE = {"br", "hr", "img", "input", "meta", "link", "source", "wbr", "area", "col",
           "track", "embed"}
BLOKY = {"p", "div", "section", "article", "header", "footer", "aside", "address",
         "figure", "figcaption", "dl", "dt", "dd", "table", "thead", "tbody", "tfoot",
         "pre", "details", "summary", "main", "hr"}
# Formátování textu. Ostatní prvky (span …) za sebou bez textu mezi nimi oddělí
# mezera: CSS je obvykle zobrazí odděleně („<span>A</span><span>B</span>“).
TEXTOVE = {"a", "strong", "em", "b", "i", "u", "s", "code", "kbd", "samp", "var", "abbr",
           "sup", "sub", "small", "mark", "q", "cite", "dfn", "bdi", "bdo", "ruby", "rt", "rp",
           "del", "ins", "wbr"}
MEZERY = re.compile(r"[\s\u00a0\u202f\u2007\u2009\u200a\u200b\u2060\ufeff]+")
POLOZKA = re.compile(r"\s*(?:> )*(- |\d+\. |\| )")


def druh(blok: str) -> str:
    """Druh řádku: `-` odrážka, `1` číslovaná položka, `|` tabulka, jinak ``."""
    shoda = POLOZKA.match(blok)
    if not shoda:
        return ""
    return {"- ": "-", "| ": "|"}.get(shoda[1], "1")
