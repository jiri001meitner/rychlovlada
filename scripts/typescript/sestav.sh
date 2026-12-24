#!/usr/bin/env bash
# Přeloží TypeScript do JavaScriptu na stroji, odkud se nasazuje:
#
#   scripts/typescript/sestav.sh <tsconfig.json> <cílový adresář>
#
# Zapíše jen soubory, kterým se změnil obsah (ostatní si nechají čas změny,
# aby je nasazení a komprese nebraly jako změněné), a smaže výstupy, ke kterým
# už není zdroj (soubory .js, které git v cíli ignoruje). Každou změnu vypíše;
# bez změny nevypíše nic. S chybou typů skončí a cíl nezmění.
set -Eeuo pipefail

tmp=""
trap '[[ -z "$tmp" ]] || rm -rf -- "$tmp"' EXIT

stale_outputs() {
  local target="$1"
  git -C "$target" rev-parse --git-dir >/dev/null 2>&1 || return 0
  git -C "$target" ls-files -z --others --ignored --exclude-standard -- '*.js'
}

main() {
  if (( $# != 2 )); then
    echo "použití: sestav.sh <tsconfig.json> <cílový adresář>" >&2
    return 2
  fi
  local config="$1" target="$2" here rel
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  tmp="$(mktemp -d)"
  if ! "$here/tsc.sh" -p "$config" --noEmit false --outDir "$tmp" >&2; then
    echo "sestav.sh: překlad $config selhal" >&2
    return 1
  fi
  mkdir -p "$target"
  while IFS= read -r -d '' rel; do
    cmp -s "$tmp/$rel" "$target/$rel" && continue
    install -D -m 0644 "$tmp/$rel" "$target/$rel"
    echo "zapsáno: $target/$rel"
  done < <(find "$tmp" -type f -name '*.js' -printf '%P\0' | sort -z)
  while IFS= read -r -d '' rel; do
    [[ -f "$tmp/$rel" ]] && continue
    rm -f -- "${target:?}/$rel"
    echo "smazáno: $target/$rel"
  done < <(stale_outputs "$target")
}

main "$@"
