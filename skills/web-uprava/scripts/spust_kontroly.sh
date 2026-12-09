#!/usr/bin/env bash
# Kontrola písem, původu zdrojů, přetékání do strany a polí s heslem nad sestaveným webem (skill web-uprava, oddíl 4).
# Pro testy projektu (npm run verify, scripts/check.sh):
#
#   bash skills/web-uprava/scripts/spust_kontroly.sh dist --expect "Archivo,Martian Mono" \
#        [--pages "/ /cs/ /kontakt/"] [--allow "Monaco,…"] [--allow-origin URL,…] [--allow-service URL,…]
#
# --allow: další povolená (systémová) písma, např. z převzatých knihoven pro kód.
# Běžící aplikace místo sestaveného webu: první argument je adresa (http://…), přihlášenou
# relaci předá --storage-state <soubor> (Playwright storageState, např. z e2e testu).
#
# Venv s Playwrightem podle requirements.txt si založí jednou v ${XDG_CACHE_HOME:-~/.cache}/web-kontroly
# (balík python3-playwright z apt je neúplný). Snímky obou variant jdou do $KONTROLY_OUT, jinak do
# dočasného adresáře, jehož cestu skript vypíše.
set -Eeuo pipefail

SERVER_PID=""   # globální: trap EXIT běží až po návratu z main()

stop_server() { [[ -z "$SERVER_PID" ]] || kill "$SERVER_PID" 2>/dev/null || true; }

die() { printf 'spust_kontroly: %s\n' "$*" >&2; exit 2; }

main() {
  local here target expect="" pages="/" allow="" allow_origin="" allow_service="" state=""
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  [[ $# -ge 1 ]] || die "chybí adresář sestaveného webu nebo adresa aplikace"
  target="$1"
  shift
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --expect) expect="$2"; shift 2 ;;
      --pages) pages="$2"; shift 2 ;;
      --allow) allow="$2"; shift 2 ;;
      --allow-origin) allow_origin="$2"; shift 2 ;;
      --allow-service) allow_service="$2"; shift 2 ;;
      --storage-state) state="$2"; shift 2 ;;
      *) die "neznámý přepínač $1" ;;
    esac
  done
  [[ -n "$expect" ]] || die "chybí --expect (určená písma z faktů projektu)"

  local cache venv python
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/web-kontroly"
  venv="$cache/venv-$(sha256sum "$here/requirements.txt" | cut -c1-12)"
  python="$venv/bin/python"
  if [[ ! -x "$python" ]]; then
    python3 -m venv "$venv"
    "$venv/bin/pip" install -q -r "$here/requirements.txt"
  fi

  local base
  if [[ "$target" =~ ^https?:// ]]; then
    base="${target%/}"
  else
    local dist port _
    dist="$(cd "$target" && pwd)" || die "adresář $target neexistuje"
    port="$("$python" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
    "$python" -m http.server "$port" --bind 127.0.0.1 --directory "$dist" >/dev/null 2>&1 &
    SERVER_PID=$!
    trap stop_server EXIT
    for _ in $(seq 50); do
      curl -fsS -o /dev/null "http://127.0.0.1:$port/" 2>/dev/null && break
      sleep 0.1
    done
    base="http://127.0.0.1:$port"
  fi

  local -a urls=() extra=()
  local page
  for page in $pages; do urls+=("$base$page"); done
  [[ -z "$state" ]] || extra=(--storage-state "$state")

  local out="${KONTROLY_OUT:-$(mktemp -d)}" status=0
  printf 'snímky: %s\n' "$out"
  "$python" "$here/kontrola_puvodu.py" "${urls[@]}" --allow-origin "$allow_origin" \
    --allow-service "$allow_service" "${extra[@]}" || status=1
  "$python" "$here/kontrola_pisem.py" "${urls[@]}" --expect "$expect" --allow "$allow" --allow-origin "$allow_origin" \
    --out "$out" "${extra[@]}" || status=1
  "$python" "$here/kontrola_preteceni.py" "${urls[@]}" "${extra[@]}" || status=1
  # type="password" jen pro heslo účtu (html-semantika.md); u sestaveného webu nad jeho HTML
  [[ -z "${dist:-}" ]] || "$python" "$here/kontrola_hesel.py" "$dist" || status=1
  return "$status"
}

main "$@"
