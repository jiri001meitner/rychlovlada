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

from ctecka import behy, zvuk
from ctecka.orca_main import Orca
from ctecka.pruchod import projit
from ctecka.rec import LogOrcy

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


def _kontext_volby(
    sirka: int,
    vyska: int,
    storage_state: str | None = None,
    headers_file: str | None = None,
) -> dict[str, Any]:
    """Volby pro Playwright new_context včetně volitelného přihlášení."""
    volby: dict[str, Any] = {"viewport": {"width": sirka, "height": vyska}}
    if storage_state:
        volby["storage_state"] = storage_state
    if headers_file:
        volby["extra_http_headers"] = json.loads(
            pathlib.Path(headers_file).read_text(encoding="utf-8")
        )
    return volby


def _pruchod(
    base: str,
    scenar: dict[str, Any],
    log: LogOrcy,
    storage_state: str | None = None,
    headers_file: str | None = None,
) -> list[dict[str, Any]]:
    sirka, vyska = scenar.get("okno", [1280, 800])
    volby = _kontext_volby(sirka, vyska, storage_state, headers_file)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        prohlizec = p.chromium.launch(
            headless=False,
            args=["--ozone-platform=wayland", "--force-renderer-accessibility"],
        )
        page = prohlizec.new_context(**volby).new_page()
        cdp = page.context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        try:
            return projit(page, cdp, log, base, scenar)
        finally:
            prohlizec.close()


def _spustit_orcu(orca: Orca, log: LogOrcy, env: dict[str, str]) -> subprocess.Popen[bytes]:
    # Systémový Python: Orca potřebuje PyGObject z balíčků distribuce.
    prikaz = ["/usr/bin/python3", str(OBAL), str(log.cesta), str(orca.program)]
    return subprocess.Popen(prikaz, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**env, **orca.prostredi()})


def _zastavit(orca: subprocess.Popen[bytes]) -> None:
    orca.terminate()
    try:
        orca.wait(timeout=3)
    except subprocess.TimeoutExpired:
        orca.kill()


def main() -> int:
    if os.environ.get("CTECKA_RELACE") != "1":
        relace = ["dbus-run-session", f"--config-file={DBUS}", "--", str(RELACE), sys.executable]
        code: int = subprocess.run([*relace, *sys.argv], check=False).returncode
        return code
    parser = argparse.ArgumentParser()
    parser.add_argument("cil", help="adresář sestaveného webu nebo adresa běžícího webu")
    parser.add_argument("--scenar", required=True, help="JSON se scénářem průchodu (projekt)")
    parser.add_argument("--log", help="kam uložit ladicí log Orcy (diagnostika)")
    parser.add_argument("--storage-state", help="Playwright storageState JSON pro přihlášený web")
    parser.add_argument("--headers-file", help="JSON soubor s HTTP hlavičkami (např. Authorization)")
    parser.add_argument("--orca", choices=["main", "system"], default="main",
                        help="Orca z main sestavená do cache (výchozí), nebo systémová")
    args = parser.parse_args()
    scenar = json.loads(pathlib.Path(args.scenar).read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory(prefix="ctecka-") as tmp:
        adresar = pathlib.Path(tmp)
        base, server = _server(args.cil)
        sink = zvuk.nacist_tichy_sink()
        rec = zvuk.RecovyServer(adresar)

        def beh(orca: Orca) -> list[dict[str, Any]]:
            log = LogOrcy(adresar / f"orca-{orca.commit or 'system'}.log")
            proces = _spustit_orcu(orca, log, env)
            try:
                time.sleep(2.0)
                return _pruchod(base, scenar, log, args.storage_state, args.headers_file)
            finally:
                _zastavit(proces)
                if args.log and log.cesta.exists():
                    shutil.copyfile(log.cesta, args.log)

        try:
            rec.spustit()
            env = {**os.environ, **rec.prostredi(), "GNOME_ACCESSIBILITY": "1"}
            if "jazyk" in scenar:
                env["LANG"] = env["LC_ALL"] = scenar["jazyk"]
            return behy.s_pojistkou(beh, args.orca)
        finally:
            rec.zastavit()
            zvuk.odebrat_sink(sink)
            if server is not None:
                server.shutdown()


if __name__ == "__main__":
    sys.exit(main())
