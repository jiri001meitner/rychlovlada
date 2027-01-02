#!/usr/bin/env bash
# Kontrola písem, původu zdrojů, přetékání do strany, polohy záhlaví, přechodu mezi stránkami, jediného sestavení a polí s heslem nad sestaveným webem (skill web-uprava, oddíl 4).
# Pro testy projektu (npm run verify, scripts/check.sh):
#
#   bash skills/web-uprava/scripts/spust_kontroly.sh dist --expect "Archivo,Martian Mono" \
#        [--pages "/ /cs/ /kontakt/"] [--allow-origin URL,…] [--allow-service URL,…]
#
# --expect je povinné: každý text musí mít písmo ze souboru webu, systémové smí být jen záloha.
# Běžící aplikace místo sestaveného webu: první argument je adresa (http://…), přihlášenou
# relaci předá --storage-state <soubor> (Playwright storageState, např. z e2e testu).
#
# Venv s Playwrightem podle requirements.txt si založí jednou v ${XDG_CACHE_HOME:-~/.cache}/web-kontroly
# (balík python3-playwright z apt je neúplný). Snímky obou variant jdou do $KONTROLY_OUT, jinak do
# dočasného adresáře, jehož cestu skript vypíše.
# Stránky se kontrolují souběžně ve skupinách: KONTROLY_SOUBEZNE (výchozí polovina jader, 1 = za sebou).
set -Eeuo pipefail

SERVER_PID=""   # globální: trap EXIT běží až po návratu z main()
GROUP_PIDS=()   # souběžné skupiny stránek; po přerušení nesmí zůstat běžet

stop_server() { [[ -z "$SERVER_PID" ]] || kill "$SERVER_PID" 2>/dev/null || true; }

cleanup() {
  local pid
  for pid in "${GROUP_PIDS[@]}"; do pkill -TERM -P "$pid" 2>/dev/null || true; kill "$pid" 2>/dev/null || true; done
  stop_server
}

die() { printf 'spust_kontroly: %s\n' "$*" >&2; exit 2; }

main() {
  trap cleanup EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  local here target expect="" pages="/" allow_origin="" allow_service="" state=""
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  [[ $# -ge 1 ]] || die "chybí adresář sestaveného webu nebo adresa aplikace"
  target="$1"
  shift
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --expect) expect="$2"; shift 2 ;;
      --pages) pages="$2"; shift 2 ;;
      --allow-origin) allow_origin="$2"; shift 2 ;;
      --allow-service) allow_service="$2"; shift 2 ;;
      --storage-state) state="$2"; shift 2 ;;
      *) die "neznámý přepínač $1" ;;
    esac
  done
  [[ -n "${expect//[, ]/}" ]] || die "chybí --expect (určená písma z faktů projektu)"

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

  # Poloha záhlaví se porovnává mezi stránkami, proto všechny najednou; krátká 404 odhalí posun bez posuvníku.
  local status=0
  local -a zahlavi=("${urls[@]}")
  [[ -z "${dist:-}" || ! -f "$dist/404.html" || " $pages " == *" /404.html "* ]] || zahlavi+=("$base/404.html")
  "$python" "$here/kontrola_zahlavi.py" "${zahlavi[@]}" "${extra[@]}" || status=1

  local out="${KONTROLY_OUT:-$(mktemp -d)}"
  printf 'snímky: %s\n' "$out"
  # Stránky se rozdělí do skupin, které běží souběžně (každá ve vlastním
  # prohlížeči); kontroly jsou stejné, jen nečekají jedna na druhou. Výstup
  # skupin se vypíše v původním pořadí stránek.
  local groups="${KONTROLY_SOUBEZNE:-$(( $(nproc) / 2 ))}" logs i
  (( groups >= 1 )) || groups=1
  (( groups <= ${#urls[@]} )) || groups=${#urls[@]}
  logs="$(mktemp -d)"
  for (( i = 0; i < groups; i++ )); do
    local -a part=()
    local j
    for (( j = i; j < ${#urls[@]}; j += groups )); do part+=("${urls[j]}"); done
    (
      rc=0
      "$python" "$here/kontrola_puvodu.py" "${part[@]}" --allow-origin "$allow_origin" \
        --allow-service "$allow_service" "${extra[@]}" || rc=1
      "$python" "$here/kontrola_pisem.py" "${part[@]}" --expect "$expect" \
        --allow-origin "$allow_origin" --out "$out" "${extra[@]}" || rc=1
      "$python" "$here/kontrola_preteceni.py" "${part[@]}" "${extra[@]}" || rc=1
      exit "$rc"
    ) >"$logs/$i.log" 2>&1 &
    GROUP_PIDS+=("$!")
  done
  for (( i = 0; i < groups; i++ )); do
    wait "${GROUP_PIDS[i]}" || status=1
    cat "$logs/$i.log"
  done
  rm -rf -- "$logs"
  # type="password" jen pro heslo účtu (html-semantika.md); u sestaveného webu nad jeho HTML
  [[ -z "${dist:-}" ]] || "$python" "$here/kontrola_hesel.py" "$dist" || status=1
  # Mezi stránkami nesmí probliknout prázdné pozadí (architektura-a-vykon.md)
  [[ -z "${dist:-}" ]] || "$python" "$here/kontrola_prechodu.py" "$dist" || status=1
  # Jedno sestavení pro test i ostrý web, adresa jen v datech (tamtéž, Sestavení a vydání)
  [[ -z "${dist:-}" ]] || "$python" "$here/kontrola_sestaveni.py" "$dist" || status=1
  return "$status"
}

main "$@"
