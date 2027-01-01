#!/usr/bin/env bash
# Mezipaměť a blikání obrázků na nasazeném webu (skill web-uprava, oddíl 4).
# Pouští se ve scripts/nasadit.sh po přepnutí testu:
#
#   bash skills/web-uprava/scripts/spust_mezipamet.sh https://test.example.cz/ [další stránky]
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
  "$venv/bin/python" -I "$here/kontrola_mezipameti.py" "$@"
}

main "$@"
