#!/usr/bin/env python3
"""Kontrola polí s heslem (standard html-semantika.md, Formuláře: `type="password"` jen pro heslo účtu).

Pole `<input type="password">` je přípustné jen jako heslo k přihlášení, registraci nebo změně hesla:
`autocomplete="current-password"` nebo `"new-password"` a ve stejném formuláři pole uživatelského jména
(`autocomplete="username"`/`"email"`, nebo `type="email"`, `name`/`id` s „user“, „login“, „email“).
Jinde (klíče, tokeny, PSK) by ho správce hesel nabídl uložit jako heslo webu, nebo jím přepsat uložené
heslo účtu; taková tajemství jsou textová pole maskovaná přes CSS s tlačítkem pro zobrazení.

Použití: kontrola_hesel.py SOUBOR_NEBO_ADRESÁŘ […]   (HTML i šablony .html.j2; adresář rekurzivně)
Návratový kód 1 = nález.
"""
from __future__ import annotations

import pathlib
import re
import sys
from html.parser import HTMLParser

PRIPONY = (".html", ".htm", ".html.j2")
HESLO_UCTU = {"current-password", "new-password"}
JMENO = re.compile(r"user|login|e-?mail", re.IGNORECASE)


class Pole(HTMLParser):
    """Projde vstupní pole a zapamatuje si, do kterého formuláře patří."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.formular = 0
        self.dalsi = 0
        self.hesla: list[tuple[int, int, dict[str, str]]] = []
        self.jmena: set[int] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "form":
            self.dalsi += 1
            self.formular = self.dalsi
        elif tag == "input":
            typ = a.get("type", "text").lower()
            autocomplete = set(a.get("autocomplete", "").lower().split())
            if typ == "password":
                self.hesla.append((self.getpos()[0], self.formular, a))
            elif typ == "email" or autocomplete & {"username", "email"} or JMENO.search(
                    a.get("name", "") + " " + a.get("id", "")):
                self.jmena.add(self.formular)

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self.formular = 0


def nalezy(text: str) -> list[str]:
    """Popis každého nepřípustného pole s heslem (řádek a důvod)."""
    pole = Pole()
    pole.feed(text)
    vysledek = []
    for radek, formular, a in pole.hesla:
        popis = f"řádek {radek}: <input type=password id={a.get('id', '?')!r}>"
        autocomplete = set(a.get("autocomplete", "").lower().split())
        if not autocomplete & HESLO_UCTU:
            vysledek.append(f"{popis} nemá autocomplete current-password ani new-password (není heslo účtu)")
        elif not formular or formular not in pole.jmena:
            vysledek.append(f"{popis} není ve formuláři s polem uživatelského jména")
    return vysledek


def soubory(cesty: list[str]) -> list[pathlib.Path]:
    vysledek = []
    for cesta in map(pathlib.Path, cesty):
        if cesta.is_dir():
            vysledek += sorted(p for p in cesta.rglob("*") if p.is_file() and p.name.endswith(PRIPONY))
        else:
            vysledek.append(cesta)
    return vysledek


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    chyby = 0
    for soubor in soubory(argv):
        for nalez in nalezy(soubor.read_text(encoding="utf-8", errors="replace")):
            print(f"FAIL {soubor}: {nalez}")
            chyby += 1
    print(f"kontrola_hesel: {'FAIL' if chyby else 'PASS'} ({chyby} nálezů)")
    return 1 if chyby else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
