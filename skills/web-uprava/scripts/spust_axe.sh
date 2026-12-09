#!/usr/bin/env bash
# Automatická kontrola přístupnosti (@axe-core/playwright, WCAG 2.2 AA, oba motivy).
# Skill web-overeni / standardy/overovani.md:
#
#   bash skills/web-uprava/scripts/spust_axe.sh dist --pages "/ /cs/"
#   bash skills/web-uprava/scripts/spust_axe.sh https://example.test --pages "/ /login" --headers-file hdr.json
set -Eeuo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cache_dir="$(bash "$here/overeni/ensure.sh")"
OVERENI_CACHE="$cache_dir" exec node "$here/overeni/kontrola_axe.mjs" "$@"
