#!/usr/bin/env bash
# Kontrola typů všeho TypeScriptu v projektu: každý tsconfig.json, který
# vychází ze společného základu (scripts/typescript/tsconfig.zaklad.json).
set -Eeuo pipefail

main() {
  local here root config rc=0
  local -a configs=()
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  root="$(cd "$here/../.." && pwd)"
  mapfile -d '' -t configs < <(find "$root" \
    \( -name node_modules -o -name .git -o -name dist \) -prune \
    -o -name tsconfig.json -exec grep -qF 'typescript/tsconfig.zaklad.json' {} \; -print0)
  for config in "${configs[@]}"; do
    "$here/tsc.sh" -p "$config" --noEmit || rc=1
  done
  return "$rc"
}

main "$@"
