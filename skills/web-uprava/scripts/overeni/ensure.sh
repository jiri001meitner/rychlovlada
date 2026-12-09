#!/usr/bin/env bash
# Sdílený pomocník: připraví npm balíky pro web-overeni do ~/.cache/web-kontroly.
set -Eeuo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
dir="$cache/overeni-$(sha256sum "$here/package.json" | cut -c1-12)"

if [[ ! -x "$dir/node_modules/.bin/lighthouse" || ! -x "$dir/node_modules/.bin/html-validate" ]]; then
  mkdir -p "$dir"
  cp "$here/package.json" "$dir/package.json"
  npm install --prefix "$dir" --no-audit --no-fund --silent >&2
fi

printf '%s\n' "$dir"
