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
    moduly = subprocess.run(["/usr/bin/pactl", "list", "short", "modules"], capture_output=True, text=True, check=True).stdout
    for radek in moduly.splitlines():
        if f"sink_name={PREDPONA}" in radek:
            pid = radek.split(f"sink_name={PREDPONA}", 1)[1].split()[0]
            if not _bezi(pid):
                subprocess.run(["/usr/bin/pactl", "unload-module", radek.split()[0]], check=False)
    return subprocess.run([
            "/usr/bin/pactl",
            "load-module",
            "module-null-sink",
            f"sink_name={SINK}",
            "sink_properties=device.description=Ticha_ctecka",
        ], capture_output=True, text=True, check=True).stdout.strip()


def _proudy_v_sinku() -> list[str]:
    """Přehrávané proudy (sink-input) v tichém sinku tohoto běhu."""
    sinky = subprocess.run(["/usr/bin/pactl", "list", "short", "sinks"], capture_output=True, text=True, check=True).stdout
    cislo = next((r.split()[0] for r in sinky.splitlines() if r.split()[1:2] == [SINK]), None)
    proudy = subprocess.run(["/usr/bin/pactl", "list", "short", "sink-inputs"], capture_output=True, text=True, check=True).stdout
    return [r.split()[0] for r in proudy.splitlines() if cislo and r.split()[1:2] == [cislo]]


def odebrat_sink(modul: str) -> None:
    """Odebere tichý sink až bez proudů: zvukový server by proud z odebraného
    sinku přesunul na výchozí výstup a zbytek promluvy by zazněl z reproduktorů."""
    for proud in _proudy_v_sinku():
        subprocess.run(["/usr/bin/pactl", "kill-sink-input", proud], check=False)
    subprocess.run(["/usr/bin/pactl", "unload-module", modul], check=False)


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
            # Timeout 0: jinak se server bez klienta po 5 s vypne, než Orca naběhne.
            f'LogLevel 3\nTimeout 0\nLogDir "{self.adresar}"\nAudioOutputMethod "pulse"\n'
            f'AudioPulseDevice "{SINK}"\nDefaultModule "espeak-ng"\n'
            'AddModule "espeak-ng" "sd_espeak-ng" "espeak-ng.conf"\n',
            encoding="utf-8",
        )
        subprocess.run([
                "/usr/bin/speech-dispatcher",
                "-d",
                "-C",
                str(conf),
                "-c",
                "unix_socket",
                "-S",
                str(self.soket),
                "-P",
                str(self.pid),
            ], env={**os.environ, **self.prostredi()}, check=True)
        time.sleep(0.5)

    def zastavit(self) -> None:
        """Ukončí server i jeho moduly řeči a počká na ně (nejvýš 5 s).
        Server při ukončování občas uvázne; co po čekání zbylo, se ukončí
        natvrdo. Procesy pozná podle adresáře běhu v příkazové řádce."""
        if not self.pid.exists():
            return
        pid = self.pid.read_text().strip()
        subprocess.run(["/usr/bin/pkill", "-TERM", "-P", pid], check=False)
        subprocess.run(["/usr/bin/kill", pid], check=False)
        konec = time.monotonic() + 5.0
        while _bezi(pid) and time.monotonic() < konec:
            time.sleep(0.1)
        subprocess.run(["/usr/bin/pkill", "-KILL", "-f", f"{self.adresar}/spd"], check=False)
