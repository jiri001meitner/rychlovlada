"""Proces Orcy během testu: jazyk, start, hlídání, že běží, a ukončení.

Když Orca skončí uprostřed testu, žádný další krok nemůže projít. Test proto
hned skončí s její chybovou hláškou, místo aby u každého kroku čekal na řeč.
"""

from __future__ import annotations

import pathlib
import subprocess

from ctecka.orca_main import Orca

OBAL = pathlib.Path(__file__).resolve().parent / "orca_obal.py"


class OrcaSkoncila(RuntimeError):
    """Orca během testu skončila; zpráva nese kód a konec jejího výpisu."""


def jazyk_prostredi(jazyk: str | None) -> dict[str, str]:
    """Proměnné jazyka scénáře. `LANGUAGE` má v gettextu přednost před
    `LC_ALL`, bez něj by Orca mluvila jazykem plochy uživatele."""
    if not jazyk:
        return {}
    return {"LANG": jazyk, "LC_ALL": jazyk, "LANGUAGE": jazyk.split(".", 1)[0]}


class ProcesOrcy:
    """Spuštěná Orca s ladicím logem `log` a výpisem v souboru vedle něj."""

    def __init__(self, orca: Orca, log: pathlib.Path, env: dict[str, str]) -> None:
        self.vypis = log.with_suffix(".vypis")
        # Systémový Python: Orca potřebuje PyGObject z balíčků distribuce.
        prikaz = ["/usr/bin/python3", str(OBAL), str(log), str(orca.program)]
        with self.vypis.open("wb") as vystup:
            self.proces = subprocess.Popen(prikaz, stdout=vystup, stderr=subprocess.STDOUT,
                                           env={**env, **orca.prostredi()})

    def over(self) -> None:
        """Vyhodí `OrcaSkoncila`, když proces už neběží."""
        kod = self.proces.poll()
        if kod is None:
            return
        radky = self.vypis.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        raise OrcaSkoncila(f"Orca skončila s kódem {kod}: " + (" / ".join(radky[-6:]) or "bez výpisu"))

    def zastavit(self) -> None:
        self.proces.terminate()
        try:
            self.proces.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proces.kill()
            self.proces.wait()
