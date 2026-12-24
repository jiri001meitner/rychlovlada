#!/usr/bin/env python3
"""Test se čtečkou obrazovky: skutečná GNOME Orca nad sestaveným webem.

    python kontrola_ctecky.py dist --scenar ctecka.json      # sestavený web
    python kontrola_ctecky.py http://127.0.0.1:4321 --scenar ctecka.json

Běží v izolované relaci (`ctecka/relace.sh`: vlastní D-Bus, AT-SPI, dconf
a headless gnome-shell), takže prohlížeč má fokus, Orca nečte terminál
a nastavení se nezapíše uživateli. Řeč jde do tichého sinku. Scénář projektu
(JSON) říká, kam jít a co stisknout; co má Orca říct, se bere ze stránky
(`ctecka/pruchod.py`). Orca i prohlížeč mluví jazykem stránky (`lang`,
`ctecka/jazyk.py`). PASS jen tehdy, když v každém kroku Orca vyslovila
celý očekávaný text. Znalost: ~/weby/knowledge/ctecka-obrazovky-orca.md.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

from ctecka import behy, jazyk, zvuk
from ctecka.orca_main import Orca
from ctecka.orca_proces import ProcesOrcy
from ctecka.prohlizec import jazyky_stranek, kontext_volby, pruchod
from ctecka.rec import LogOrcy

RELACE = pathlib.Path(__file__).resolve().parent / "ctecka" / "relace.sh"
DBUS = pathlib.Path(__file__).resolve().parent / "ctecka" / "dbus-relace.conf"


def _server(cil: str) -> tuple[str, http.server.ThreadingHTTPServer | None]:
    """Adresa webu: zadaná, nebo vlastní HTTP server nad adresářem buildu."""
    if cil.startswith(("http://", "https://")):
        return cil.rstrip("/"), None
    obsluha = functools.partial(http.server.SimpleHTTPRequestHandler, directory=cil)
    obsluha.log_message = lambda *_a, **_k: None  # type: ignore[attr-defined]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), obsluha)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}", server


def _vady_jazyka(stranky: list[dict[str, Any]], jazyky: list[str], ocekavany: str | None) -> list[dict[str, Any]]:
    """Neúspěšný výsledek za každou stránku bez `lang` nebo v jiném jazyce."""
    vady = []
    for stranka, lang in zip(stranky, jazyky, strict=True):
        if chyba := jazyk.chyba_jazyka(lang, stranka.get("jazyk", ocekavany)):
            vady.append({"popis": f"{stranka['adresa']}: jazyk stránky", "ocekavano": [], "rec": [], "chyby": [chyba]})
    return vady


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

        stranky = scenar["stranky"]
        volby = kontext_volby(*scenar.get("okno", [1280, 800]), args.storage_state, args.headers_file)

        def skupina(orca: Orca, lang: str, cast: list[dict[str, Any]], cesta: pathlib.Path) -> list[dict[str, Any]]:
            env_jazyka = {**env, **jazyk.prostredi(lang)}
            proces = ProcesOrcy(orca, cesta, env_jazyka)
            try:
                time.sleep(2.0)
                return pruchod(base, cast, LogOrcy(cesta, proces.over), volby, env_jazyka)
            finally:
                proces.zastavit()
                if args.log and cesta.exists():
                    with open(args.log, "ab") as vystup:
                        vystup.write(cesta.read_bytes())

        def beh(orca: Orca) -> list[dict[str, Any]]:
            if args.log:
                pathlib.Path(args.log).write_bytes(b"")
            vysledky: list[dict[str, Any]] = []
            for poradi, (lang, cast) in enumerate(jazyk.skupiny(stranky, jazyky)):
                cesta = adresar / f"orca-{orca.commit or 'system'}-{poradi}.log"
                vysledky += skupina(orca, lang, cast, cesta)
            return vysledky

        try:
            rec.spustit()
            env = {**os.environ, **rec.prostredi(), "GNOME_ACCESSIBILITY": "1"}
            jazyky = jazyky_stranek(base, stranky, volby, env)
            if vady := _vady_jazyka(stranky, jazyky, scenar.get("jazyk")):
                return behy.vypsat_vady(vady)
            return behy.s_pojistkou(beh, args.orca)
        finally:
            rec.zastavit()
            zvuk.odebrat_sink(sink)
            if server is not None:
                server.shutdown()


if __name__ == "__main__":
    sys.exit(main())
