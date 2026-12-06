"""Spustí Orcu (`/usr/bin/orca`) s ladicím logem zapisovaným po řádcích.

    python3 orca_obal.py <ladicí log>

Orca 50 otevírá `--debug-file` s blokovou vyrovnávací pamětí a nevolá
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
    puvodni = builtins.open

    def otevrit(soubor, mode="r", *args, **kwargs):  # type: ignore[no-untyped-def]
        if soubor == log and "w" in mode:
            kwargs["buffering"] = 1
        return puvodni(soubor, mode, *args, **kwargs)

    builtins.open = otevrit
    sys.argv = [ORCA, "--debug-file", log]
    runpy.run_path(ORCA, run_name="__main__")


if __name__ == "__main__":
    main()
