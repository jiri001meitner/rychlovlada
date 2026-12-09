#!/usr/bin/env bash
# Laboratorní měření výkonu Lighthouse (mobilní profil, simulovaný throttling,
# medián ze 3 běhů). Skill web-overeni / standardy/overovani.md:
#
#   bash skills/web-uprava/scripts/spust_lighthouse.sh dist --pages "/ /cs/"
#   bash skills/web-uprava/scripts/spust_lighthouse.sh https://example.test --pages "/ /login" --headers-file hdr.json
set -Eeuo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cache_dir="$(bash "$here/overeni/ensure.sh")"
OVERENI_CACHE="$cache_dir" exec node "$here/overeni/kontrola_lighthouse.mjs" "$@"
