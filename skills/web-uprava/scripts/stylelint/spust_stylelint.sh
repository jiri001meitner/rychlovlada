#!/usr/bin/env bash
# Kontrola CSS podle standardů pro weby (skill web-uprava, oddíl 4):
#
#   bash skills/web-uprava/scripts/stylelint/spust_stylelint.sh 'src/**/*.{css,astro}' [další globy]
#
# Stylelint ve verzích z package.json vedle tohoto skriptu si nainstaluje jednou
# do ${XDG_CACHE_HOME:-~/.cache}/web-kontroly; projekt ho v závislostech mít nemusí.
set -Eeuo pipefail

main() {
  local here cache dir
  [[ $# -ge 1 ]] || { echo "spust_stylelint: chybí glob souborů" >&2; exit 2; }
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
  dir="$cache/stylelint-$(sha256sum "$here/package.json" | cut -c1-12)"
  if [[ ! -x "$dir/node_modules/.bin/stylelint" ]]; then
    mkdir -p "$dir"
    cp "$here/package.json" "$dir/package.json"
    npm install --prefix "$dir" --no-audit --no-fund --silent
  fi
  "$dir/node_modules/.bin/stylelint" --config "$here/standardy.mjs" \
    --config-basedir "$dir" --allow-empty-input "$@"
}

main "$@"
