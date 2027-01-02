#!/usr/bin/env bash
# Jednou sestaví vydání z pushnutého commitu a přepne na něj `test` na vps.wg.
# Ostrý web je zatím na GitHub Pages a sestavuje se z `main` týmž skriptem
# scripts/sestavit.sh.
set -Eeuo pipefail

# shellcheck source=scripts/nasazeni-spolecne.sh
source "$(dirname "${BASH_SOURCE[0]}")/nasazeni-spolecne.sh"

overit_nastroje git node npm python3 bundle rsync ssh curl
cd "${KOREN}"

overit_commit() {
  local zmeny vzdalena
  zmeny="$(git status --porcelain)"
  [[ -z "${zmeny}" ]] || chyba "necommitnuté změny, nejdřív commit a push:"$'\n'"${zmeny}"
  vzdalena="$(git rev-parse --abbrev-ref '@{upstream}')" || chyba "větev nemá vzdálený protějšek"
  git fetch --quiet || chyba "stav na GitHubu nejde ověřit"
  [[ "$(git rev-parse HEAD)" == "$(git rev-parse '@{upstream}')" ]] \
    || chyba "HEAD se liší od ${vzdalena}, nejdřív push (nebo pull)"
}

krok "Kontrola, že je stav commitnutý a pushnutý"
overit_commit

commit="$(git rev-parse --short HEAD)"
vydani="$(date -u +%Y%m%d-%H%M%S)-${commit}"

krok "Sestavení vydání ${vydani}"
scripts/sestavit.sh
node scripts/postbuild.ts
overit_dist_produkce

krok "Nahrání do ${SERVER}:${WEB_ROOT}/releases/${vydani}/"
nahrat_vydani "${vydani}"

krok "Přepnutí odkazu test"
prepnout_odkaz test "${vydani}"

zkontrolovat_web test
overit_ochranu_testu
info "NA TESTU, lze zkoušet: https://${TEST_HOST}/ (kontroly běží dál)"

krok "Povinné kontroly vydání"
scripts/check.sh
bash skills/web-uprava/scripts/spust_mezipamet.sh "https://${TEST_HOST}/"
prepnout_odkaz test-overeny "${vydani}"

krok "Úklid starých vydání"
uklidit_vydani
