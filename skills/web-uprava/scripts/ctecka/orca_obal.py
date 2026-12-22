"""Spustí Orcu s ladicím logem zapisovaným po řádcích.

    python3 orca_obal.py <ladicí log> [<program Orcy>]

Program je výchozí `/usr/bin/orca`, nebo Orca z main sestavená do cache
(`orca_main.py`). Orca 50 otevírá `--debug-file` s blokovou vyrovnávací pamětí a nevolá
`flush`, takže řeč se v logu objeví až po kusech (8 KiB) a nejde přiřadit
ke kroku průchodu. Obal otevře jen tento soubor s `buffering=1`; Orcu
samotnou nemění. Bez `--replace`: ten ukončí i Orcu, kterou uživatel
používá na své ploše.
"""

from __future__ import annotations

import builtins
import runpy
import sys

ORCA = "/usr/bin/orca"


def main() -> None:
    log = sys.argv[1]
    program = sys.argv[2] if len(sys.argv) > 2 else ORCA
    puvodni = builtins.open

    def otevrit(soubor, mode="r", *args, **kwargs):  # type: ignore[no-untyped-def]
        if soubor == log and "w" in mode:
            kwargs["buffering"] = 1
        return puvodni(soubor, mode, *args, **kwargs)

    builtins.open = otevrit
    sys.argv = [program, "--debug-file", log]
    runpy.run_path(program, run_name="__main__")


if __name__ == "__main__":
    main()
