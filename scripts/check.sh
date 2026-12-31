#!/usr/bin/env bash
# Kontrola projektu rychlovlada (skill zakladani-repozitare v linuxadm):
#  - změněné soubory (s --all celý repozitář): shellcheck, ruff, pylint při .pylintrc
#    a limit délky (scripts/agent_guard/guard_project_check.py, kopie z linuxadm),
#  - překlad skriptů webu z TypeScriptu (_ts/ → assets/),
#  - build webu Jekyllem do dočasného adresáře, llms-full.txt a kontrola llms.txt (jako CI),
#    písma z původu webu, původ zdrojů, přetékání a stálá poloha záhlaví, obrázky a externí odkazy.
#
#   scripts/check.sh          # změny proti HEAD
#   scripts/check.sh --all    # celý repozitář (přehled dluhu)
set -Eeuo pipefail

main() {
  local root
  root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
  python3 "${root}/scripts/agent_guard/guard_project_check.py" "${root}" "$@"
  bash "${root}/scripts/typescript/sestav.sh" "${root}/_ts/tsconfig.json" "${root}/assets"
  local site
  site="$(mktemp -d)"
  local result=0
  (cd -- "${root}" && bundle exec jekyll build --quiet -d "${site}") || result=$?
  if [[ "${result}" -eq 0 ]]; then
    python3 -I "${root}/skills/web-uprava/scripts/llms_full.py" "${site}" || result=$?
    python3 -I "${root}/skills/web-uprava/scripts/kontrola_llms.py" "${site}" || result=$?
    python3 -I "${root}/skills/web-uprava/scripts/externi_odkazy.py" "${site}" || result=$?
    python3 "${root}/scripts/obrazky.py" --kontrola || result=$?
    python3 -I "${root}/skills/web-uprava/scripts/kontrola_medii.py" "${site}" --jen-obrazky || result=$?
    bash "${root}/skills/web-uprava/scripts/spust_kontroly.sh" "${site}" --expect "Lora,Open Sans" \
      --pages "/ /about.html /contact.html /sluzby.html /posts/ /2025/09/04/v-patky-opet-pro-vas.html" || result=$?
  fi
  rm -rf -- "${site}"
  return "${result}"
}

main "$@"
