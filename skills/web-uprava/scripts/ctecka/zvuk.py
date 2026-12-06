"""Řeč čtečky do ticha: vlastní speech-dispatcher s výstupem do `module-null-sink`.

Orca potřebuje funkční řečový server, jinak řeč nevytváří. Do reproduktorů
nejde nic; doklad o vyslovení je ladicí log Orcy (`rec.py`), ne zvuk.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import time

PREDPONA = "web_kontroly_ctecka_"
# Vlastní sink pro každý běh: souběžné testy (verify ve dvou projektech)
# si ho jinak navzájem odeberou.
SINK = f"{PREDPONA}{os.getpid()}"


def _bezi(pid: str) -> bool:
    return pid.isdigit() and pathlib.Path(f"/proc/{pid}").exists()


def nacist_tichy_sink() -> str:
    """Načte tichý sink tohoto běhu (zbylé po skončených bězích odstraní); vrací id modulu."""
    moduly = subprocess.check_output(["pactl", "list", "short", "modules"], text=True)
    for radek in moduly.splitlines():
        if f"sink_name={PREDPONA}" in radek:
            pid = radek.split(f"sink_name={PREDPONA}", 1)[1].split()[0]
            if not _bezi(pid):
                subprocess.run(["pactl", "unload-module", radek.split()[0]], check=False)
    return subprocess.check_output(
        [
            "pactl",
            "load-module",
            "module-null-sink",
            f"sink_name={SINK}",
            "sink_properties=device.description=Ticha_ctecka",
        ],
        text=True,
    ).strip()


def odebrat_sink(modul: str) -> None:
    subprocess.run(["pactl", "unload-module", modul], check=False)


class RecovyServer:
    """speech-dispatcher na vlastním soketu, ať se nemíchá s uživatelovým."""

    def __init__(self, adresar: pathlib.Path) -> None:
        self.adresar = adresar
        self.soket = adresar / "spd.sock"
        self.pid = adresar / "spd.pid"

    def prostredi(self) -> dict[str, str]:
        return {"SPEECHD_ADDRESS": f"unix_socket:{self.soket}", "PULSE_SINK": SINK}

    def spustit(self) -> None:
        conf = self.adresar / "spd"
        (conf / "clients").mkdir(parents=True)
        shutil.copytree("/etc/speech-dispatcher/modules", conf / "modules")
        (conf / "speechd.conf").write_text(
            f'LogLevel 3\nLogDir "{self.adresar}"\nAudioOutputMethod "pulse"\n'
            f'AudioPulseDevice "{SINK}"\nDefaultModule "espeak-ng"\n'
            'AddModule "espeak-ng" "sd_espeak-ng" "espeak-ng.conf"\n',
            encoding="utf-8",
        )
        subprocess.run(
            [
                "speech-dispatcher",
                "-d",
                "-C",
                str(conf),
                "-c",
                "unix_socket",
                "-S",
                str(self.soket),
                "-P",
                str(self.pid),
            ],
            env={**os.environ, **self.prostredi()},
            check=True,
        )
        time.sleep(0.5)

    def zastavit(self) -> None:
        if self.pid.exists():
            subprocess.run(["kill", self.pid.read_text().strip()], check=False)
