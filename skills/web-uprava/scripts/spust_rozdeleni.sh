#!/usr/bin/env bash
# Stránka načítá jen CSS a JS, které používá (skill web-uprava, oddíl 4).
# Pro testy projektu (npm run check:rozdeleni ve verify), nad sestaveným webem:
#
#   bash skills/web-uprava/scripts/spust_rozdeleni.sh dist [--ignore 'REGEX' …]
#
# Venv podle requirements.txt sdílí se spust_kontroly.sh (${XDG_CACHE_HOME:-~/.cache}/web-kontroly).
set -Eeuo pipefail

main() {
  local here cache venv
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
  venv="$cache/venv-$(sha256sum "$here/requirements.txt" | cut -c1-12)"
  if [[ ! -x "$venv/bin/python" ]]; then
    python3 -m venv "$venv"
    "$venv/bin/pip" install -q -r "$here/requirements.txt"
  fi
  "$venv/bin/python" -I "$here/kontrola_rozdeleni.py" "$@"
}

main "$@"
