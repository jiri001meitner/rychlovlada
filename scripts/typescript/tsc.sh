#!/usr/bin/env bash
# TypeScript ve verzi z package-lock.json tohoto adresáře:
#
#   scripts/typescript/tsc.sh -p <tsconfig.json> [další volby tsc]
#
# Balíky se instalují jednou do ${XDG_CACHE_HOME:-~/.cache}/linuxadm podle
# otisku zámku. Typy Node (@types/node) i samotného balíku typescript se
# hledají tamtéž (--typeRoots).
set -Eeuo pipefail

main() {
  local here cache dir
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/linuxadm"
  dir="$cache/typescript-$(sha256sum "$here/package-lock.json" | cut -c1-12)"
  if [[ ! -x "$dir/node_modules/.bin/tsc" ]]; then
    rm -rf -- "$dir.tmp"
    mkdir -p "$dir.tmp"
    cp "$here/package.json" "$here/package-lock.json" "$dir.tmp/"
    npm ci --prefix "$dir.tmp" --no-audit --no-fund --silent >&2
    rm -rf -- "$dir"
    mv -- "$dir.tmp" "$dir"
  fi
  "$dir/node_modules/.bin/tsc" --typeRoots "$dir/node_modules/@types,$dir/node_modules" "$@"
}

main "$@"
