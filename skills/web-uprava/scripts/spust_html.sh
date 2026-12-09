#!/usr/bin/env bash
# Validace sestaveného HTML (html-validate). Skill web-overeni / overovani.md:
#
#   bash skills/web-uprava/scripts/spust_html.sh dist
#   bash skills/web-uprava/scripts/spust_html.sh https://example.test --pages "/ /login /legal" --headers-file hdr.json
set -Eeuo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cache_dir="$(bash "$here/overeni/ensure.sh")"
OVERENI_CACHE="$cache_dir" exec node "$here/overeni/kontrola_html.mjs" "$@"
