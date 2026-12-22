#!/usr/bin/env bash
# Test se čtečkou obrazovky (Orca) nad sestaveným webem, pro testy projektu
# (npm run verify, scripts/check.sh). Skill web-uprava, oddíl 4:
#
#   bash skills/web-uprava/scripts/spust_ctecku.sh dist --scenar e2e/ctecka.json [--log orca.log]
#
# Venv s Playwrightem podle requirements.txt je společný s kontrolou písem
# (${XDG_CACHE_HOME:-~/.cache}/web-kontroly). Chybí-li v systému Orca,
# gnome-shell nebo speech-dispatcher, skript skončí chybou: kontrolu nejde
# přeskočit potichu.
#
# Orca je z hlavní větve, sestavená do ${XDG_CACHE_HOME:-~/.cache}/web-kontroly/orca
# (ctecka/orca_main.py); bez balíků pro sestavení běží systémová a výsledek
# nese řádek VAROVÁNÍ. --orca system spustí rovnou systémovou.
set -Eeuo pipefail

main() {
  local here cache venv python nastroj
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  for nastroj in orca gnome-shell speech-dispatcher dbus-run-session pactl; do
    command -v "$nastroj" >/dev/null || { printf 'spust_ctecku: chybí %s\n' "$nastroj" >&2; exit 2; }
  done
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
  venv="$cache/venv-$(sha256sum "$here/requirements.txt" | cut -c1-12)"
  python="$venv/bin/python"
  if [[ ! -x "$python" ]]; then
    python3 -m venv "$venv"
    "$venv/bin/pip" install -q -r "$here/requirements.txt"
  fi
  # Orca potřebuje okno, tedy plný Chromium ve verzi daného Playwrightu. Stažený se přeskočí.
  "$python" -m playwright install --no-shell chromium >&2
  # Výpisy gnome-shellu a služeb relace jdou do logu, výsledek na stdout.
  local relace_log
  relace_log="$(mktemp -t ctecka-relace-XXXXXX.log)"
  if "$python" "$here/kontrola_ctecky.py" "$@" 2>"$relace_log"; then
    rm -f "$relace_log"
  else
    local status=$?
    grep -A15 -E '^Traceback|^FAIL|Error:' "$relace_log" | tail -20 >&2 || true
    printf 'spust_ctecku: výpisy relace v %s\n' "$relace_log" >&2
    return "$status"
  fi
}

main "$@"
