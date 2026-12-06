#!/usr/bin/env python3
"""Test se čtečkou obrazovky: skutečná GNOME Orca nad sestaveným webem.

    python kontrola_ctecky.py dist --scenar ctecka.json      # sestavený web
    python kontrola_ctecky.py http://127.0.0.1:4321 --scenar ctecka.json

Běží v izolované relaci (`ctecka/relace.sh`: vlastní D-Bus, AT-SPI, dconf
a headless gnome-shell), takže prohlížeč má fokus, Orca nečte terminál
a nastavení se nezapíše uživateli. Řeč jde do tichého sinku. Scénář projektu
(JSON) říká, kam jít a co stisknout; co má Orca říct, se bere ze stránky
(`ctecka/pruchod.py`). PASS jen tehdy, když v každém kroku Orca vyslovila
celý očekávaný text. Znalost: ~/weby/knowledge/ctecka-obrazovky-orca.md.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

from ctecka import zvuk
from ctecka.pruchod import projit
from ctecka.rec import LogOrcy
from playwright.sync_api import sync_playwright

RELACE = pathlib.Path(__file__).resolve().parent / "ctecka" / "relace.sh"
DBUS = pathlib.Path(__file__).resolve().parent / "ctecka" / "dbus-relace.conf"
OBAL = pathlib.Path(__file__).resolve().parent / "ctecka" / "orca_obal.py"


def _server(cil: str) -> tuple[str, http.server.ThreadingHTTPServer | None]:
    """Adresa webu: zadaná, nebo vlastní HTTP server nad adresářem buildu."""
    if cil.startswith(("http://", "https://")):
        return cil.rstrip("/"), None
    obsluha = functools.partial(http.server.SimpleHTTPRequestHandler, directory=cil)
    obsluha.log_message = lambda *_a, **_k: None  # type: ignore[attr-defined]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), obsluha)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}", server


def _vypis(vysledky: list[dict[str, Any]]) -> int:
    chyb = 0
    for v in vysledky:
        stav = "FAIL" if v["chyby"] else "PASS"
        chyb += bool(v["chyby"])
        print(f"{stav}  {v['popis']}")
        print(f"      očekáváno: {' | '.join(v['ocekavano']) or '-'}")
        print(f"      Orca:      {' | '.join(v['rec']) or '(ticho)'}")
        for chyba in v["chyby"]:
            print(f"      ! {chyba}")
    if not vysledky:
        print("FAIL: scénář nemá žádný krok", file=sys.stderr)
        return 1
    if all(not v["rec"] for v in vysledky):
        print("FAIL: Orca nevyslovila nic (relace, AT-SPI nebo řečový server)", file=sys.stderr)
        return 1
    print(f"RESULT: {'FAIL' if chyb else 'PASS'} ({len(vysledky) - chyb}/{len(vysledky)} kroků)")
    return 1 if chyb else 0


def _pruchod(base: str, scenar: dict[str, Any], log: LogOrcy) -> list[dict[str, Any]]:
    sirka, vyska = scenar.get("okno", [1280, 800])
    with sync_playwright() as p:
        prohlizec = p.chromium.launch(
            headless=False,
            args=["--ozone-platform=wayland", "--force-renderer-accessibility"],
        )
        page = prohlizec.new_context(viewport={"width": sirka, "height": vyska}).new_page()
        cdp = page.context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        try:
            return projit(page, cdp, log, base, scenar)
        finally:
            prohlizec.close()


def main() -> int:
    if os.environ.get("CTECKA_RELACE") != "1":
        os.execvp(
            "dbus-run-session",
            [
                "dbus-run-session",
                f"--config-file={DBUS}",
                "--",
                str(RELACE),
                sys.executable,
                *sys.argv,
            ],
        )
    parser = argparse.ArgumentParser()
    parser.add_argument("cil", help="adresář sestaveného webu nebo adresa běžícího webu")
    parser.add_argument("--scenar", required=True, help="JSON se scénářem průchodu (projekt)")
    parser.add_argument("--log", help="kam uložit ladicí log Orcy (diagnostika)")
    args = parser.parse_args()
    scenar = json.loads(pathlib.Path(args.scenar).read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory(prefix="ctecka-") as tmp:
        adresar = pathlib.Path(tmp)
        base, server = _server(args.cil)
        sink = zvuk.nacist_tichy_sink()
        rec = zvuk.RecovyServer(adresar)
        orca: subprocess.Popen[bytes] | None = None
        try:
            rec.spustit()
            env = {**os.environ, **rec.prostredi(), "GNOME_ACCESSIBILITY": "1"}
            if "jazyk" in scenar:
                env["LANG"] = env["LC_ALL"] = scenar["jazyk"]
            log = LogOrcy(adresar / "orca.log")
            # Systémový Python: Orca potřebuje PyGObject z balíčků distribuce.
            orca = subprocess.Popen(
                ["/usr/bin/python3", str(OBAL), str(log.cesta)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            time.sleep(2.0)
            return _vypis(_pruchod(base, scenar, log))
        finally:
            if args.log and (adresar / "orca.log").exists():
                shutil.copyfile(adresar / "orca.log", args.log)
            if orca is not None:
                orca.terminate()
                try:
                    orca.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    orca.kill()
            rec.zastavit()
            zvuk.odebrat_sink(sink)
            if server is not None:
                server.shutdown()


if __name__ == "__main__":
    sys.exit(main())
