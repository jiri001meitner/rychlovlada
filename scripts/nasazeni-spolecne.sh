#!/usr/bin/env bash
# Společné části nasazení webu rychlovlada.cz (jen pro source).
# Test běží na vps.wg, ostrý web je zatím na GitHub Pages.
KOREN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly KOREN
readonly SERVER="${RYCHLOVLADA_WEB_SERVER:-vps.wg}"
readonly WEB_ROOT="${RYCHLOVLADA_WEB_ROOT:-/var/www/rychlovlada-web}"
readonly DIST="${KOREN}/_site"
readonly PONECHAT_VYDANI=6
readonly KANONICKA_ADRESA="https://rychlovlada.cz/"
readonly TEST_HOST="${RYCHLOVLADA_TEST_HOST:-test.rychlovlada.cz}"

chyba() { printf '\033[31mCHYBA:\033[0m %s\n' "$*" >&2; exit 1; }
krok() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
info() { printf '    %s\n' "$*"; }

overit_nastroje() {
  local chybi=() n
  for n in "$@"; do
    command -v "${n}" >/dev/null 2>&1 || chybi+=("${n}")
  done
  ((${#chybi[@]} == 0)) || chyba "chybí nástroje: ${chybi[*]}"
}

na_serveru() {
  local argumenty
  printf -v argumenty '%q ' "$@"
  { printf 'set -Eeuo pipefail\nset -- %s\n' "${argumenty}"; cat; } \
    | ssh -o BatchMode=yes "${SERVER}" bash -s
}

cil_odkazu() {
  na_serveru "${WEB_ROOT}/$1" <<'SKRIPT'
[[ -L "$1" ]] && basename "$(readlink -- "$1")" || true
SKRIPT
}

je_produkcni_html() {
  local html
  html="$(cat)"
  [[ "${html}" == *"<link rel=\"canonical\" href=\"${KANONICKA_ADRESA}\""* ]] \
    && [[ "${html}" != *noindex* ]]
}

overit_dist_produkce() {
  je_produkcni_html <"${DIST}/index.html" \
    || chyba "dist/ nejde vydat (kanonická adresa nebo noindex)"
}

overit_vydani() {
  na_serveru "${WEB_ROOT}/releases/$1/index.html" <<'SKRIPT' | je_produkcni_html \
    || chyba "vydání $1 chybí nebo ho nejde vydat; spusť scripts/nasadit.sh"
[[ -f "$1" ]] && cat -- "$1" || true
SKRIPT
  info "releases/$1: lze vydat"
}

prepnout_odkaz() {
  na_serveru "${WEB_ROOT}" "$1" "$2" <<'SKRIPT' || chyba "odkaz $1 nejde přepnout na $2"
cd "$1"
[[ -d "releases/$3" ]] || { echo "vydání releases/$3 neexistuje" >&2; exit 1; }
ln -sfn "releases/$3" ".$2.novy"
mv -Tf ".$2.novy" "$2"
SKRIPT
  info "$1 → releases/$2"
}

nahrat_vydani() {
  local vydani="$1"
  rsync -rlptz --delay-updates '--chown=root:root' '--chmod=D755,F644' \
    --link-dest="${WEB_ROOT}/test/" "${DIST}/" "${SERVER}:${WEB_ROOT}/releases/${vydani}/"
}

# Cesty stránek, jejichž HTML se mezi vydáními $1 a $2 liší, přibylo nebo
# zmizelo. Otisky v /_astro/ ani stránky s noindex se nepočítají.
zmenene_stranky() {
  na_serveru "${WEB_ROOT}/releases" "$1" "$2" <<'SKRIPT'
cd "$1"
otisk() {
  [[ -f "$1" ]] || { echo chybi; return; }
  sed -E 's#/_astro/[^"'\'' )]+##g' -- "$1" | sha256sum
}
{ (cd "$2" && find . -name index.html); (cd "$3" && find . -name index.html); } | sort -u \
  | while read -r soubor; do
    [[ "$(otisk "$2/${soubor}")" == "$(otisk "$3/${soubor}")" ]] && continue
    grep -qs 'content="noindex' -- "$3/${soubor}" && continue
    cesta="${soubor#.}"
    echo "${cesta%index.html}"
  done
SKRIPT
}

uklidit_vydani() {
  na_serveru "${WEB_ROOT}" "${PONECHAT_VYDANI}" <<'SKRIPT'
cd "$1/releases"
chranene=""
for odkaz in prod test test-overeny prod-predchozi; do
  [[ -L "../${odkaz}" ]] || continue
  chranene+="$(basename "$(readlink -- "../${odkaz}")")"$'\n'
done
find . -mindepth 1 -maxdepth 1 -type d -printf '%T@ %f\n' | sort -rn | tail -n "+$(($2 + 1))" \
  | while read -r _ vydani; do
    grep -qxF -- "${vydani}" <<<"${chranene}" && continue
    rm -rf -- "${vydani}"
    echo "    smazáno staré vydání ${vydani}"
  done
SKRIPT
}

# Test smí vidět jen VPN: adresa mimo seznam (smyčka serveru) dostane ipinfo.
overit_ochranu_testu() {
  na_serveru "${TEST_HOST}" <<'SKRIPT' || chyba "test není chráněný přes ipinfo (role v linuxadm)"
for cesta in / /llms.txt /neexistuje/; do
  odpoved="$(curl -sS --max-time 15 --interface 127.0.0.1 --resolve "$1:443:127.0.0.1" \
    -w '\n%{http_code}' "https://$1${cesta}")"
  [[ "${odpoved##*$'\n'}" == 403 && "${odpoved}" != */_astro/* ]] || exit 1
done
SKRIPT
  info "test mimo VPN ukazuje jen ipinfo"
}

zkontrolovat_web() {
  local odkaz="$1" host url hlavicky
  host="rychlovlada.cz"
  [[ "${odkaz}" == test ]] && host="${TEST_HOST}"
  url="https://${host}/"
  local curl=(curl -sS --connect-to "${host}:443:${SERVER}:443")
  hlavicky="$("${curl[@]}" -o /dev/null -D - -H 'Accept-Encoding: br' "${url}")" \
    || chyba "${url} neodpovídá"
  grep -qi '^content-encoding: br' <<<"${hlavicky}" \
    || chyba "${url}: chybí Content-Encoding: br"
  grep -qi '^content-security-policy: ' <<<"${hlavicky}" \
    || chyba "${url}: chybí CSP"
  if [[ "${odkaz}" == prod ]]; then
    grep -qi '^x-robots-tag:.*noindex' <<<"${hlavicky}" \
      && chyba "${url}: hlavička X-Robots-Tag zakazuje indexaci"
  fi
  info "${url}: br a CSP v pořádku"
}
