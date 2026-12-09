#!/usr/bin/env bash
# Kontrola tajemství nástrojem Gitleaks v kontejneru Docker. Skill web-overeni:
#
#   bash skills/web-uprava/scripts/spust_gitleaks.sh .          # pracovní strom (dir)
#   bash skills/web-uprava/scripts/spust_gitleaks.sh --git .    # včetně historie gitu
#
# Verzi image ověřuj skillem aktualni-verze. Výstup je vždy redigovaný (--redact).
set -Eeuo pipefail

IMAGE="ghcr.io/gitleaks/gitleaks:v8.30.1"

main() {
  local mode="dir" target=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --git) mode="git"; shift ;;
      --dir) mode="dir"; shift ;;
      -h|--help)
        echo "Použití: spust_gitleaks.sh [--dir|--git] <adresář>"
        return 0
        ;;
      *) target="$1"; shift ;;
    esac
  done
  [[ -n "$target" ]] || target="."
  [[ -d "$target" ]] || { echo "spust_gitleaks: adresář neexistuje: $target" >&2; return 2; }
  command -v docker >/dev/null || { echo "spust_gitleaks: chybí docker" >&2; return 2; }

  local abs_target
  abs_target="$(cd "$target" && pwd)"
  docker run --rm --user "$(id -u):$(id -g)" \
    -v "$abs_target:/repo:ro" \
    "$IMAGE" "$mode" /repo --no-banner --redact
}

main "$@"
