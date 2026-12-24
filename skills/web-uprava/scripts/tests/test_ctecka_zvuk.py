"""Tichý sink čtečky (ctecka/zvuk.py): na konci běhu nic nezazní z reproduktorů."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka import zvuk

SINKY = (
    "60\talsa_output.pci-0000_2f_00.4.analog-stereo\tPipeWire\ts32le 2 ch 48000 Hz\tRUNNING\n"
    f"71\t{zvuk.SINK}\tPipeWire\tfloat32le 2 ch 48000 Hz\tRUNNING\n"
)
PROUDY = (
    "3097\t60\t3095\tPipeWire\ts16le 1 ch 24000 Hz\n"  # řeč uživatele: zůstává
    "4120\t71\t4118\tPipeWire\ts16le 1 ch 22050 Hz\n"  # dohrávka testu: zrušit
)


def _pactl(prikaz: list[str], **_volby: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(prikaz, 0, stdout=SINKY if prikaz[-1] == "sinks" else PROUDY)


def _zmeny(run: mock.MagicMock) -> list[list[str]]:
    """Příkazy, které něco mění (bez výpisů `pactl list`)."""
    return [c.args[0] for c in run.call_args_list if c.args[0][1] != "list"]


class OdebraniSinku(unittest.TestCase):
    def test_zrusi_jen_proudy_tichého_sinku_a_pak_ho_odebere(self) -> None:
        with mock.patch.object(zvuk.subprocess, "run", side_effect=_pactl) as run:
            zvuk.odebrat_sink("536870913")
        prikazy = _zmeny(run)
        self.assertEqual(
            prikazy,
            [["/usr/bin/pactl", "kill-sink-input", "4120"], ["/usr/bin/pactl", "unload-module", "536870913"]],
        )

    def test_bez_tichého_sinku_neruší_cizí_proudy(self) -> None:
        def bez_sinku(prikaz: list[str], **_volby: object) -> subprocess.CompletedProcess[str]:
            vystup = SINKY.splitlines()[0] + "\n" if prikaz[-1] == "sinks" else PROUDY
            return subprocess.CompletedProcess(prikaz, 0, stdout=vystup)

        with mock.patch.object(zvuk.subprocess, "run", side_effect=bez_sinku) as run:
            zvuk.odebrat_sink("7")
        self.assertEqual(_zmeny(run), [["/usr/bin/pactl", "unload-module", "7"]])


class Zastaveni(unittest.TestCase):
    def test_uvazly_server_se_ukonci(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ctecka-") as tmp:
            adresar = pathlib.Path(tmp)
            server = zvuk.RecovyServer(adresar)
            uvazly = subprocess.Popen(
                [sys.executable, "-c",
                 "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print(flush=True); time.sleep(60)",
                 f"{adresar}/spd"], stdout=subprocess.PIPE)
            assert uvazly.stdout is not None
            uvazly.stdout.readline()
            server.pid.write_text(str(uvazly.pid), encoding="utf-8")
            with mock.patch.object(zvuk.time, "monotonic", side_effect=[0.0, 1.0, 9.0]):
                server.zastavit()
            self.assertEqual(uvazly.wait(timeout=5), -9)
            uvazly.stdout.close()


if __name__ == "__main__":
    unittest.main()
