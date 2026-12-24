"""Výběr Orcy pro test a pojistka proti chybě ve vývojové Orce.

Test běží s Orcou z main (`orca_main.py`). Když s ní selže a existuje
poslední dobrý commit (test s ním celý prošel), zopakuje se s ním:

- projde: chybu přinesla nová Orca, ne web. Výsledek testu je ten
  s posledním dobrým commitem a výpis nese varování s rozsahem commitů;
- selže i tak: chyba je ve webu (nebo v obou), test selže.

Když Orcu z main nejde sestavit (chybí balíky, síť), test běží se
systémovou Orcou a výpis to řekne. Nic se nepřeskočí potichu.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from typing import Any

from ctecka import orca_main
from ctecka.orca_main import Orca
from ctecka.orca_proces import OrcaSkoncila

Vysledky = list[dict[str, Any]]


def kod(vysledky: Vysledky) -> int:
    """1, když některý krok selhal, scénář je prázdný nebo Orca mlčela celou dobu."""
    if not vysledky or all(not v["rec"] for v in vysledky):
        return 1
    return 1 if any(v["chyby"] for v in vysledky) else 0


def vypsat(vysledky: Vysledky, orca: Orca) -> int:
    """Úplný výpis kroků a souhrn; vrací návratový kód testu."""
    chyb = 0
    for v in vysledky:
        chyb += bool(v["chyby"])
        print(f"{'FAIL' if v['chyby'] else 'PASS'}  {v['popis']}")
        print(f"      očekáváno: {' | '.join(v['ocekavano']) or '-'}")
        print(f"      Orca:      {' | '.join(v['rec']) or '(ticho)'}")
        for chyba in v["chyby"]:
            print(f"      ! {chyba}")
    if not vysledky:
        print("FAIL: scénář nemá žádný krok", file=sys.stderr)
    elif all(not v["rec"] for v in vysledky):
        print("FAIL: Orca nevyslovila nic (relace, AT-SPI nebo řečový server)", file=sys.stderr)
    stav = "FAIL" if kod(vysledky) else "PASS"
    print(f"RESULT: {stav} ({len(vysledky) - chyb}/{len(vysledky)} kroků, {orca.popis})")
    return kod(vysledky)


def vypsat_vady(vady: Vysledky) -> int:
    """Vady stránek, se kterými průchod se čtečkou nemá smysl spustit."""
    for vada in vady:
        print(f"FAIL  {vada['popis']}")
        for chyba in vada["chyby"]:
            print(f"      ! {chyba}")
    print(f"RESULT: FAIL ({len(vady)} stránek se špatným jazykem, čtečka se nespustila)")
    return 1


def _neuspesne(vysledky: Vysledky) -> str:
    kroky = [v["popis"] for v in vysledky if v["chyby"]]
    return "; ".join(kroky) or "Orca nevyslovila nic"


def vybrat(volba: str) -> tuple[Orca, Orca | None]:
    """Orca pro test a záložní poslední dobrá; při `system` jen systémová."""
    if volba == "system":
        return orca_main.systemova(), None
    try:
        return orca_main.pripravit()
    except orca_main.NejdeSestavit as chyba:
        print(f"VAROVÁNÍ: Orcu z main nejde připravit, běží systémová Orca: {chyba}")
        return orca_main.systemova(), None


def _spustit(beh: Callable[[Orca], Vysledky], orca: Orca) -> Vysledky:
    """Průchod; Orca, která skončila, je jeden neúspěšný výsledek s důvodem."""
    try:
        return beh(orca)
    except OrcaSkoncila as chyba:
        return [{"popis": "běh Orcy", "ocekavano": [], "rec": [], "chyby": [str(chyba)]}]


def s_pojistkou(beh: Callable[[Orca], Vysledky], volba: str) -> int:
    """Spustí test s vybranou Orcou, při selhání zopakuje s poslední dobrou."""
    orca, zaloha = vybrat(volba)
    vysledky = _spustit(beh, orca)
    if kod(vysledky) == 0 or zaloha is None:
        hotovo = vypsat(vysledky, orca)
        if hotovo == 0:
            orca_main.zapsat_dobrou(orca)
        return hotovo
    print(f"VAROVÁNÍ: s {orca.popis} test selhal ({_neuspesne(vysledky)}); "
          f"opakuji s posledním dobrým commitem ({zaloha.popis})")
    hotovo = vypsat(_spustit(beh, zaloha), zaloha)
    if hotovo == 0:
        print(f"VAROVÁNÍ: chybu přinesla Orca main mezi {zaloha.commit} a {orca.commit}, "
              "ne web; https://gitlab.gnome.org/GNOME/orca/-/compare/"
              f"{zaloha.commit}...{orca.commit}")
    return hotovo
