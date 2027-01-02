#!/usr/bin/env bash
# Jediné sestavení webu, stejné pro test (scripts/nasadit.sh) i ostrý web
# (GitHub Pages). Adresa webu je jen v _config.yml (url).
#
#   scripts/sestavit.sh [adresář]   # výchozí _site
set -Eeuo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
cil="${1:-_site}"
bash scripts/typescript/sestav.sh _ts/tsconfig.json assets
bundle exec jekyll build --quiet -d "${cil}"
for skript in llms_full externi_odkazy otisky_medii; do
  python3 -I "skills/web-uprava/scripts/${skript}.py" "${cil}"
done
