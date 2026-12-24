"""Spustí Orcu izolovanou od ostatních Orc uživatele, s logem po řádcích.

    python3 orca_obal.py <ladicí log> [<program Orcy>]

Program je výchozí `/usr/bin/orca`, nebo Orca z main sestavená do cache
(`orca_main.py`). Obal mění jen to, co se týká běhu vedle jiné Orcy:

- `other_orcas`: Orca při startu hledá přes `pgrep -x orca` jiné Orcy téhož
  uživatele, bez ohledu na relaci, a když nějakou najde (i ukončenou, na
  kterou rodič nepočkal), hned skončí. Souběžný test v jiném projektu nebo
  čtečka na ploše uživatele by tak test umlčely. V izolované relaci jiná
  Orca není, proto je seznam prázdný;
- `set_process_name`: proces testu se nejmenuje `orca`, takže stejnou
  kontrolou nezabrání ve startu čtečky uživatele ani jiného testu
  a `orca --replace` ho neukončí;
- Orca 50 otevírá `--debug-file` s blokovou vyrovnávací pamětí a nevolá
  `flush`, takže řeč se v logu objeví až po kusech (8 KiB) a nejde přiřadit
  ke kroku průchodu. Obal otevře jen tento soubor s `buffering=1`.
"""

from __future__ import annotations

import builtins
import importlib.machinery
import importlib.util
import sys
from types import ModuleType

ORCA = "/usr/bin/orca"
NAHRADY = {"other_orcas": list, "set_process_name": lambda _nazev: True}


def nacist(program: str) -> ModuleType:
    """Program Orcy jako modul s náhradami pro izolovaný běh."""
    loader = importlib.machinery.SourceFileLoader("orca_program", program)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    modul = importlib.util.module_from_spec(spec)
    loader.exec_module(modul)
    for nazev, nahrada in NAHRADY.items():
        if not callable(getattr(modul, nazev, None)):
            raise SystemExit(f"orca_obal: {program} nemá funkci {nazev}, "
                             "Orca se změnila; uprav NAHRADY v ctecka/orca_obal.py")
        setattr(modul, nazev, nahrada)
    return modul


def main() -> int:
    log = sys.argv[1]
    program = sys.argv[2] if len(sys.argv) > 2 else ORCA
    puvodni = builtins.open

    def otevrit(soubor, mode="r", *args, **kwargs):  # type: ignore[no-untyped-def]
        if soubor == log and "w" in mode:
            kwargs["buffering"] = 1
        return puvodni(soubor, mode, *args, **kwargs)

    builtins.open = otevrit
    sys.argv = [program, "--debug-file", log]
    # Bez zápisu bajtkódu: vedle /usr/bin/orca ani do cache sestavení nepatří.
    sys.dont_write_bytecode = True
    kod: int = nacist(program).main()
    return kod


if __name__ == "__main__":
    sys.exit(main())
