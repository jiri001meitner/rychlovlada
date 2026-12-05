"""Společné čtení llms.txt a mapování URL na soubory sestaveného webu.

Formát llms.txt určuje standard ai-citelnost.md (llmstxt.org v2.1).
Používají ho llms_full.py a kontrola_llms.py. Jen standardní knihovna.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

ODKAZ = re.compile(r"^- \[(?P<nazev>[^\]]+)\]\((?P<url>[^)\s]+)\)(?P<zbytek>.*)$")


@dataclass
class Oddil:
    """Oddíl H2 souboru llms.txt."""

    nazev: str
    odkazy: list[tuple[str, str]] = field(default_factory=list)   # (název, URL)
    chyby: list[str] = field(default_factory=list)


@dataclass
class LlmsTxt:
    """Rozebraný llms.txt."""

    nadpis: str = ""
    shrnuti: str = ""
    oddily: list[Oddil] = field(default_factory=list)
    chyby: list[str] = field(default_factory=list)


def rozeber(text: str) -> LlmsTxt:
    """Rozebere llms.txt a zapíše porušení formátu do chyby."""
    vysledek = LlmsTxt()
    radky = text.split("\n")
    if text.startswith("﻿"):
        vysledek.chyby.append("soubor začíná BOM")
    if "\r" in text:
        vysledek.chyby.append("konce řádků nejsou LF")
    if not text.endswith("\n"):
        vysledek.chyby.append("chybí nový řádek na konci")
    h1 = [r for r in radky if r.startswith("# ")]
    if len(h1) != 1 or not radky[0].startswith("# "):
        vysledek.chyby.append("první řádek musí být jediný nadpis H1 (`# Název`)")
    vysledek.nadpis = h1[0][2:].strip() if h1 else ""
    oddil: Oddil | None = None
    for cislo, radek in enumerate(radky, 1):
        if radek.startswith("> ") and oddil is None and not vysledek.shrnuti:
            vysledek.shrnuti = radek[2:].strip()
        elif radek.startswith("## "):
            oddil = Oddil(radek[3:].strip())
            vysledek.oddily.append(oddil)
        elif radek.lower().startswith("base url:"):
            vysledek.chyby.append(f"řádek {cislo}: `Base URL:` se nepoužívá, odkazy jsou absolutní")
        elif oddil is not None and radek.startswith(("- ", "* ")):
            shoda = ODKAZ.match(radek)
            if not shoda or (shoda["zbytek"] and not shoda["zbytek"].startswith(": ")):
                oddil.chyby.append(f"řádek {cislo}: položka není `- [název](URL): popis`")
            else:
                oddil.odkazy.append((shoda["nazev"], shoda["url"]))
    if not vysledek.shrnuti:
        vysledek.chyby.append("chybí shrnutí v citaci (`> …`) před prvním oddílem H2")
    if not vysledek.oddily:
        vysledek.chyby.append("chybí oddíly H2 se seznamy odkazů")
    for o in vysledek.oddily:
        vysledek.chyby.extend(o.chyby)
        if not o.odkazy:
            vysledek.chyby.append(f"oddíl „{o.nazev}“ nemá žádný odkaz")
    return vysledek


def hlavni_odkazy(llms: LlmsTxt) -> list[tuple[str, str]]:
    """Odkazy z oddílů H2 kromě `## Optional`, v pořadí, bez opakování."""
    videno: set[str] = set()
    vystup = []
    for oddil in llms.oddily:
        if oddil.nazev.lower() == "optional":
            continue
        for nazev, url in oddil.odkazy:
            if url not in videno:
                videno.add(url)
                vystup.append((nazev, url))
    return vystup


def soubor_pro_url(dist: Path, url: str) -> Path | None:
    """Soubor sestaveného webu, který statický server vrátí pro cestu URL."""
    cesta = urlsplit(url).path or "/"
    zaklad = dist / cesta.lstrip("/")
    kandidati = [zaklad / "index.html"] if cesta.endswith("/") else [
        zaklad, zaklad.with_name(zaklad.name + ".html"), zaklad / "index.html"]
    for kandidat in kandidati:
        if kandidat.is_file() and dist.resolve() in kandidat.resolve().parents:
            return kandidat
    return None


def origin(url: str) -> str:
    """Schéma a host URL (`https://example.cz`)."""
    casti = urlsplit(url)
    return f"{casti.scheme}://{casti.netloc}"
