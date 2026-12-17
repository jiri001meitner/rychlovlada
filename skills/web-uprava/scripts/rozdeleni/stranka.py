"""Rozbor jedné sestavené stránky: použité třídy, id, atributy a načtené styly a skripty."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

# Statický import i dynamický `import('…')` s doslovnou cestou (i se zbytkem skládaným
# za během, např. `import('/static/x.js' + verze)`): třídy, které líně načtený modul
# vytváří, stránka používá, jakmile se modul načte.
IMPORT_RE = re.compile(r"""(?:\bimport\s*\(?\s*|\bfrom\s*)["']([^"']+\.m?js)["']""")
SLOVO_RE = re.compile(r"[A-Za-z_][\w-]*")
# Vazba atributu ve Vue (`:class`, `v-bind:class`) a Alpine (`x-bind:class`): prvek atribut
# dostane až za běhu, ale šablona ho v HTML má. Slova hodnoty vazby `class` a `id` jsou
# možné třídy a id (výraz `{ 'aktivni': x }` i `x ? 'a' : 'b'`); spíš se promine, než nahlásí.
VAZBA_RE = re.compile(r"^(?::|v-bind:|x-bind:)(.+)$")


@dataclass
class Stranka:
    """Co stránka obsahuje (třídy, id, atributy) a co načítá (styly, skripty)."""

    cesta: Path
    tridy: set[str] = field(default_factory=set)
    idcka: set[str] = field(default_factory=set)
    atributy: set[str] = field(default_factory=set)
    styly: list[tuple[str, str]] = field(default_factory=list)  # (zdroj, obsah)
    skripty: list[tuple[str, str]] = field(default_factory=list)
    slova_js: set[str] = field(default_factory=set)

    def zna(self, druh: str, nazev: str) -> bool:
        """Třída, id nebo atribut je v HTML nebo jako slovo v řetězci skriptu stránky."""
        sada = {"t": self.tridy, "i": self.idcka, "a": self.atributy}[druh]
        return nazev in sada or nazev in self.slova_js


class _Parser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.prvky: list[tuple[str, dict[str, str]]] = []
        self.text: list[tuple[str, str]] = []
        self._v: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        self.prvky.append((tag, a))
        if tag == "style" or (
            tag == "script"
            and "src" not in a
            and a.get("type", "") in ("", "module", "text/javascript")
        ):
            self._v = tag

    def handle_endtag(self, tag: str) -> None:
        self._v = None

    def handle_data(self, data: str) -> None:
        if self._v:
            self.text.append((self._v, data))


def _soubor(dist: Path, stranka: Path, odkaz: str) -> Path | None:
    url = urlsplit(odkaz)
    if url.scheme or url.netloc:
        return None
    zaklad = dist if url.path.startswith("/") else stranka.parent
    cil = (zaklad / url.path.lstrip("/")).resolve()
    return cil if cil.is_file() and dist.resolve() in cil.parents else None


def _skript(dist: Path, soubor: Path, videne: set[Path], stranka: Stranka) -> None:
    """Načte modul a jeho importy, statické i dynamické s doslovnou cestou."""
    if soubor in videne:
        return
    videne.add(soubor)
    obsah = soubor.read_text(encoding="utf-8", errors="replace")
    stranka.skripty.append((str(soubor.relative_to(dist.resolve())), obsah))
    for m in IMPORT_RE.finditer(obsah):
        dalsi = _soubor(dist, soubor, m.group(1))
        if dalsi:
            _skript(dist, dalsi, videne, stranka)


def nacti(dist: Path, cesta: Path) -> Stranka:
    """Rozebere sestavenou stránku a načte její místní styly a skripty."""
    p = _Parser()
    p.feed(cesta.read_text(encoding="utf-8", errors="replace"))
    s = Stranka(cesta)
    videne: set[Path] = set()
    for tag, a in p.prvky:
        s.tridy.update(a.get("class", "").split())
        if a.get("id"):
            s.idcka.add(a["id"])
        s.atributy.update(a)
        for nazev, hodnota in a.items():
            vazba = VAZBA_RE.match(nazev)
            if not vazba:
                continue
            cil = vazba.group(1)
            s.atributy.add(cil)
            if cil == "class":
                s.tridy.update(SLOVO_RE.findall(hodnota))
            elif cil == "id":
                s.idcka.update(SLOVO_RE.findall(hodnota))
        if tag == "link" and "stylesheet" in a.get("rel", "").split():
            soubor = _soubor(dist, cesta, a.get("href", ""))
            if soubor:
                s.styly.append(
                    (
                        str(soubor.relative_to(dist.resolve())),
                        soubor.read_text(encoding="utf-8"),
                    )
                )
        if tag == "script" and a.get("src"):
            soubor = _soubor(dist, cesta, a["src"])
            if soubor:
                _skript(dist, soubor, videne, s)
    for i, (druh, obsah) in enumerate(p.text):
        if druh == "style":
            s.styly.append((f"<style> č. {i + 1}", obsah))
        else:
            s.skripty.append((f"<script> č. {i + 1}", obsah))
            for m in IMPORT_RE.finditer(obsah):
                soubor = _soubor(dist, cesta, m.group(1))
                if soubor:
                    _skript(dist, soubor, videne, s)
    # Všechna slova skriptu, ne jen řetězce: párování uvozovek v minifikovaném
    # kódu je křehké a třída může vzniknout i skládáním. Kontrola tak spíš
    # promine, než aby hlásila třídu, kterou skript přidává.
    for _, obsah in s.skripty:
        s.slova_js.update(SLOVO_RE.findall(obsah))
    return s
