"""Tichý sink čtečky (ctecka/zvuk.py): na konci běhu nic nezazní z reproduktorů."""

from __future__ import annotations

import pathlib
import sys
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


def _pactl(prikaz: list[str], text: bool = True) -> str:
    return SINKY if prikaz[-1] == "sinks" else PROUDY


class OdebraniSinku(unittest.TestCase):
    def test_zrusi_jen_proudy_tichého_sinku_a_pak_ho_odebere(self) -> None:
        with mock.patch.object(zvuk.subprocess, "check_output", side_effect=_pactl), \
                mock.patch.object(zvuk.subprocess, "run") as run:
            zvuk.odebrat_sink("536870913")
        prikazy = [c.args[0] for c in run.call_args_list]
        self.assertEqual(
            prikazy,
            [["pactl", "kill-sink-input", "4120"], ["pactl", "unload-module", "536870913"]],
        )

    def test_bez_tichého_sinku_neruší_cizí_proudy(self) -> None:
        def bez_sinku(prikaz: list[str], text: bool = True) -> str:
            return SINKY.splitlines()[0] + "\n" if prikaz[-1] == "sinks" else PROUDY

        with mock.patch.object(zvuk.subprocess, "check_output", side_effect=bez_sinku), \
                mock.patch.object(zvuk.subprocess, "run") as run:
            zvuk.odebrat_sink("7")
        self.assertEqual([c.args[0] for c in run.call_args_list], [["pactl", "unload-module", "7"]])


if __name__ == "__main__":
    unittest.main()
