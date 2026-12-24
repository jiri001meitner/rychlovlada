"""Co Orca skutečně vyslovila: řádky `SPEECH OUTPUT` z jejího ladicího logu.

Log se čte po krocích průchodu: krok si zapamatuje délku logu, provede akci
a počká, až Orca domluví. Řeč kroku je jen to, co přibylo, takže text
vyslovený u jiného prvku krok nesplní.
"""

from __future__ import annotations

import pathlib
import re
import time
import unicodedata
from collections.abc import Callable

from ctecka.jazyk import primarni

# Za textem je hlas: Orca 50 ` {'established': …}` na jednom řádku, Orca 52
# (main) bez mezery a hlas s jazykem rozepsaný na další řádky.
_RADEK = re.compile(r"SPEECH OUTPUT: '(.*)' ?(?:\{.*)?$")

# Hlas, kterým promluvu dostal speech-dispatcher (následuje za ní).
_HLAS = re.compile(r"^\s*SD rate .*, language (\S+)$")


def norm(text: str) -> str:
    """Text k porovnání: bez diakritických variant, velikosti písmen a interpunkce."""
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


class LogOrcy:
    """Ladicí log Orcy (`orca --debug-file`). `over` se volá při čekání na řeč
    a vyhodí výjimku, když Orca už neběží."""

    def __init__(self, cesta: pathlib.Path, over: Callable[[], None] = lambda: None) -> None:
        self.cesta = cesta
        self.over = over

    def delka(self) -> int:
        return self.cesta.stat().st_size if self.cesta.exists() else 0

    def vyslovene(self, od: int = 0) -> list[str]:
        """Texty, které Orca poslala do řeči od bajtu `od`, bez opakování za sebou."""
        if not self.cesta.exists():
            return []
        with self.cesta.open("rb") as soubor:
            soubor.seek(od)
            data = soubor.read().decode("utf-8", errors="replace")
        texty: list[str] = []
        for radek in data.splitlines():
            shoda = _RADEK.search(radek)
            if shoda and shoda.group(1).strip() and (not texty or texty[-1] != shoda.group(1)):
                texty.append(shoda.group(1))
        return texty

    def hlasy(self, od: int = 0) -> list[tuple[str, str]]:
        """Promluvy od bajtu `od` s jazykem hlasu, kterým zazněly."""
        if not self.cesta.exists():
            return []
        with self.cesta.open("rb") as soubor:
            soubor.seek(od)
            data = soubor.read().decode("utf-8", errors="replace")
        hlasy: list[tuple[str, str]] = []
        text = ""
        for radek in data.splitlines():
            if shoda := _RADEK.search(radek):
                text = shoda.group(1)
            elif (shoda := _HLAS.match(radek)) and text:
                hlasy.append((text, shoda.group(1)))
        return hlasy

    def pockej_na_ticho(self, od: int, ticho_s: float = 1.2, nejdele_s: float = 8.0) -> list[str]:
        """Počká, až Orca po akci domluví (log se `ticho_s` nemění); vrací řeč kroku."""
        konec = time.monotonic() + nejdele_s
        posledni, zmena = self.delka(), time.monotonic()
        while time.monotonic() < konec:
            self.over()
            time.sleep(0.1)
            ted = self.delka()
            if ted != posledni:
                posledni, zmena = ted, time.monotonic()
            elif time.monotonic() - zmena >= ticho_s and self.vyslovene(od):
                break
        return self.vyslovene(od)

    def pockej_na_texty(self, od: int, texty: list[str], nejdele_s: float = 6.0) -> list[str]:
        """Počká, až Orca vysloví i zbylé očekávané texty (zdvořilou živou oblast ohlásí
        až po pauze za předchozí řečí, delší než `ticho_s`); vrací řeč kroku."""
        konec = time.monotonic() + nejdele_s
        while time.monotonic() < konec and not all(obsahuje(t, self.vyslovene(od)) for t in texty):
            self.over()
            time.sleep(0.1)
        return self.vyslovene(od)


def obsahuje(ocekavane: str, rec: list[str]) -> bool:
    """Vyslovila Orca v kroku celý očekávaný text celými slovy (i v navazujících promluvách)?"""
    return bool(norm(ocekavane)) and f" {norm(ocekavane)} " in f" {norm(' '.join(rec))} "


def chyba_hlasu(text: str, jazyky: set[str], hlasy: list[tuple[str, str]]) -> str | None:
    """Zazněl text prvku hlasem v jazyce prvků kroku (`lang`, SC 3.1.1 a 3.1.2)?"""
    jeho = [(t, h) for t, h in hlasy if obsahuje(t, [text]) or obsahuje(text, [t])]
    if not jeho:
        return f"z logu Orcy nejde zjistit, jakým hlasem zaznělo {text!r}"
    jine = [(t, h) for t, h in jeho if primarni(h) not in {primarni(j) for j in jazyky}]
    if jine:
        return f"{jine[0][0]!r} zaznělo hlasem {jine[0][1]!r}, prvek je v jazyce {', '.join(sorted(jazyky))}"
    return None
