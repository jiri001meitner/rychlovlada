#!/usr/bin/env bash
# Vypíše adresy stránek, které změnil poslední commit, pro oznámení vyhledávačům
# (.github/workflows/notify-search-engines.yml). Jen adresy ze sitemapy ostrého webu.
# Změna šablony, stylu nebo dat se týká všech stránek, proto pak vypíše celou sitemapu.
set -Eeuo pipefail

main() {
  local web="https://rychlovlada.cz" sitemapa soubor adresa
  local -a zmenene=()
  sitemapa="$(curl -fsS --retry 3 --max-time 30 "${web}/sitemap.xml" | grep -oP '(?<=<loc>)[^<]+' | grep "^${web}/")"
  while IFS= read -r soubor; do
    case "${soubor}" in
      _posts/*)
        adresa="${web}/$(sed -E 's#^_posts/([0-9]{4})-([0-9]{2})-([0-9]{2})-(.*)\.(md|html)$#\1/\2/\3/\4.html#' <<<"${soubor}")" ;;
      _*) zmenene=(); break ;;
      *.html) adresa="${web}/${soubor%index.html}" ;;
      *) continue ;;
    esac
    if grep -qxF -- "${adresa}" <<<"${sitemapa}"; then zmenene+=("${adresa}"); fi
  done < <(git diff --name-only HEAD^ HEAD)
  if ((${#zmenene[@]})); then printf '%s\n' "${zmenene[@]}"; else printf '%s\n' "${sitemapa}"; fi
}

main "$@"
