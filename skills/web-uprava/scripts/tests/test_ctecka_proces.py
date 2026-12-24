"""Proces Orcy: běh vedle jiné Orcy, konec během testu, jazyk (ctecka/orca_obal, orca_proces)."""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka import behy, orca_main, orca_proces
from ctecka.orca_main import Orca
from ctecka.orca_proces import OrcaSkoncila, ProcesOrcy
from ctecka.rec import LogOrcy

# Zkrácená /usr/bin/orca: stejná kontrola jiné Orcy i přejmenování procesu.
PROGRAM = '''
import ctypes, os, subprocess, sys
def set_process_name(name):
    return ctypes.CDLL(None).prctl(15, name.encode(), 0, 0, 0) == 0
def other_orcas():
    return [1]
def main():
    set_process_name("orca")
    if other_orcas():
        print("Another screen reader process is already running")
        return 1
    with open(sys.argv[2], "w") as log:
        log.write(open("/proc/self/comm").read())
        log.write("LANGUAGE=" + os.environ.get("LANGUAGE", ""))
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''


class Zaklad(unittest.TestCase):
    def setUp(self) -> None:
        docasny = tempfile.TemporaryDirectory()
        self.addCleanup(docasny.cleanup)
        self.tmp = pathlib.Path(docasny.name)

    def proces(self, text: str, env: dict[str, str] | None = None) -> ProcesOrcy:
        program = self.tmp / "orca"
        program.write_text(text, encoding="utf-8")
        proces = ProcesOrcy(Orca(None, program), self.tmp / "o.log", {**os.environ, **(env or {})})
        self.addCleanup(proces.zastavit)
        return proces


class Obal(Zaklad):
    def test_jina_orca_nevadi_a_proces_se_nejmenuje_orca(self) -> None:
        proces = self.proces(PROGRAM, orca_proces.jazyk_prostredi("en_US.UTF-8"))
        self.assertEqual(proces.proces.wait(timeout=10), 0, proces.vypis.read_text())
        comm, jazyk = (self.tmp / "o.log").read_text().splitlines()
        self.assertNotEqual(comm, "orca")
        self.assertEqual(jazyk, "LANGUAGE=en_US")

    def test_zmenena_orca_je_chyba_ne_ticho(self) -> None:
        proces = self.proces("def main():\n    return 0\n")
        self.assertNotEqual(proces.proces.wait(timeout=10), 0)
        with self.assertRaisesRegex(OrcaSkoncila, "nemá funkci other_orcas"):
            proces.over()

    def test_nainstalovana_orca_ma_nahrazovane_funkce(self) -> None:
        if not orca_main.SYSTEMOVA.exists():
            self.skipTest("Orca není nainstalovaná")
        text = orca_main.SYSTEMOVA.read_text(encoding="utf-8")
        for nazev in ("other_orcas", "set_process_name"):
            self.assertIn(f"def {nazev}(", text)


class Konec(Zaklad):
    def test_cekani_na_rec_skonci_hned_s_duvodem(self) -> None:
        proces = self.proces("raise RuntimeError('rozbito')\n")
        proces.proces.wait(timeout=10)
        zacatek = time.monotonic()
        with self.assertRaisesRegex(OrcaSkoncila, "kódem 1.*rozbito"):
            LogOrcy(self.tmp / "o.log", proces.over).pockej_na_ticho(0)
        self.assertLess(time.monotonic() - zacatek, 2.0)

    def test_bezici_orca_projde_a_zastavi_se_bez_zombie(self) -> None:
        proces = self.proces("import time\ntime.sleep(60)\n")
        proces.over()
        proces.zastavit()
        self.assertIsNotNone(proces.proces.returncode)

    def test_vysledek_testu_je_fail_s_duvodem(self) -> None:
        def beh(_orca: Orca) -> behy.Vysledky:
            raise OrcaSkoncila("Orca skončila s kódem 1: důvod")

        vystup = io.StringIO()
        with contextlib.redirect_stdout(vystup), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(behy.s_pojistkou(beh, "system"), 1)
        self.assertIn("důvod", vystup.getvalue())


class Jazyk(unittest.TestCase):
    def test_language_ma_jazyk_scenare(self) -> None:
        self.assertEqual(orca_proces.jazyk_prostredi("cs_CZ.UTF-8"),
                         {"LANG": "cs_CZ.UTF-8", "LC_ALL": "cs_CZ.UTF-8", "LANGUAGE": "cs_CZ"})

    def test_bez_jazyka_beze_zmeny(self) -> None:
        self.assertEqual(orca_proces.jazyk_prostredi(None), {})


if __name__ == "__main__":
    unittest.main()
