"""Jazyk testu podle `lang` stránky: `en` je anglická Orca, `cs` česká atd.

Jazyk stránky dostane Orca (vlastní hlášky, výchozí hlas) i prohlížeč (jazyk
názvů oblastí a tabulek hlásí podle svého prostředí, ne podle stránky).
Jazyk plochy uživatele test neovlivní. Systém nemusí mít locale všech jazyků
webu vygenerované, proto si je test vytvoří do cache a předá v `LOCPATH`.
"""

from __future__ import annotations

import itertools
import locale
import os
import pathlib
import re
import subprocess
import tempfile
from typing import Any

LOCALEDEF = "/usr/bin/localedef"


class NeznamyJazyk(RuntimeError):
    """Pro `lang` stránky nejde připravit jazykové prostředí."""


def primarni(lang: str) -> str:
    """Hlavní jazyk značky: `pt-BR`, `cs_CZ.UTF-8` -> `pt`, `cs`."""
    return re.split(r"[-_.@]", lang.strip(), maxsplit=1)[0].lower()


def nazev_locale(lang: str) -> str:
    """Locale pro značku jazyka: `pt-BR` -> `pt_BR`, `cs` -> `cs_CZ`."""
    shoda = re.fullmatch(r"([a-z]{2,3})[-_]([a-z]{2})", lang.strip(), re.IGNORECASE)
    if shoda:
        return f"{shoda[1].lower()}_{shoda[2].upper()}"
    nazev = locale.normalize(f"{primarni(lang)}.UTF-8").split(".", 1)[0]
    if "_" not in nazev:
        raise NeznamyJazyk(f"jazyk stránky {lang!r} nemá známé locale")
    return nazev


def _pripravit(nazev: str) -> pathlib.Path:
    """Vygeneruje locale do cache (hotové přeskočí); vrací adresář pro `LOCPATH`."""
    zaklad = pathlib.Path(os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache")
    adresar = zaklad / "web-kontroly" / "locale"
    cil = adresar / f"{nazev}.UTF-8"
    if cil.is_dir():
        return adresar
    adresar.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=adresar, prefix=".nove-") as tmp:
        nove = pathlib.Path(tmp) / cil.name
        hotovo = subprocess.run([LOCALEDEF, "-i", nazev, "-f", "UTF-8", str(nove)],
                                capture_output=True, text=True, check=False)
        if not nove.is_dir():
            raise NeznamyJazyk(f"locale {nazev} nejde vytvořit (balík locales): {hotovo.stderr.strip()[-300:]}")
        try:
            nove.rename(cil)
        except OSError:
            if not cil.is_dir():  # jinak ho mezitím vytvořil souběžný test
                raise
    return adresar


def prostredi(lang: str) -> dict[str, str]:
    """Proměnné jazyka. `LANGUAGE` má v gettextu přednost před `LC_ALL`,
    bez něj by platil jazyk plochy uživatele."""
    nazev = nazev_locale(lang)
    uplny = f"{nazev}.UTF-8"
    return {"LANG": uplny, "LC_ALL": uplny, "LANGUAGE": nazev, "LOCPATH": str(_pripravit(nazev))}


def chyba_jazyka(lang: str, ocekavany: str | None) -> str | None:
    """Vada `lang` stránky: chybí, nebo není jazyk, který scénář očekává (SC 3.1.1)."""
    if not lang:
        return "stránka nemá na <html> atribut lang (SC 3.1.1)"
    if ocekavany and primarni(lang) != primarni(ocekavany):
        return f"stránka má lang={lang!r}, scénář očekává {ocekavany!r} (SC 3.1.1)"
    return None


def skupiny(stranky: list[dict[str, Any]], jazyky: list[str]) -> list[tuple[str, list[dict[str, Any]]]]:
    """Po sobě jdoucí stránky ve stejném jazyce: každá skupina má vlastní Orcu."""
    dvojice = zip(jazyky, stranky, strict=True)
    return [(lang, [s for _, s in cast]) for lang, cast in itertools.groupby(dvojice, key=lambda d: d[0])]
