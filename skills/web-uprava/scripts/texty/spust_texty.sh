#!/usr/bin/env bash
# Texty oddělené od kódu a přeložitelné (skill web-uprava, oddíl 4):
#
#   bash skills/web-uprava/scripts/texty/spust_texty.sh <projekt> [--vse] [volby]
#
# Volby popisuje kontrola.ts. Parser TypeScriptu ve verzi z package.json vedle
# tohoto skriptu se nainstaluje jednou do ${XDG_CACHE_HOME:-~/.cache}/web-kontroly.
set -Eeuo pipefail

main() {
  local here cache dir
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
  dir="$cache/texty-$(sha256sum "$here/package.json" | cut -c1-12)"
  if [[ ! -f "$dir/node_modules/@typescript/typescript6/lib/typescript.js" ]]; then
    mkdir -p "$dir"
    cp "$here/package.json" "$dir/package.json"
    npm install --prefix "$dir" --no-audit --no-fund --silent
  fi
  TEXTY_TYPESCRIPT="$dir/node_modules/@typescript/typescript6/lib/typescript.js" node "$here/kontrola.ts" "$@"
}

main "$@"
