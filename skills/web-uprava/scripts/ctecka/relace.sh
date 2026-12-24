#!/usr/bin/env bash
# Izolovaná relace pro test se čtečkou (kontrola_ctecky.py ji spouští přes
# dbus-run-session): vlastní D-Bus, dconf, sběrnice AT-SPI a headless
# gnome-shell. Prohlížeč je v ní jediné okno, takže má fokus a Orca nečte
# terminál. Nastavení Orcy ani plochy se nezapíše do uživatelova dconf.
set -Eeuo pipefail

dir=$(mktemp -d -t ctecka-relace-XXXXXX)
disp="wayland-ctecka-$$"
pids=()
trap 'kill "${pids[@]}" 2>/dev/null || true; rm -rf "$dir"' EXIT

export XDG_CONFIG_HOME="$dir/config"
mkdir -p "$XDG_CONFIG_HOME"
# Vlastní adresář soketů: sběrnice AT-SPI má soket v $XDG_RUNTIME_DIR/at-spi,
# ve společném by Orca četla i souběžný test a aplikace na ploše uživatele.
# Zvuk zůstává na serveru uživatele (tichý sink, zvuk.py).
export PULSE_SERVER="${PULSE_SERVER:-unix:$XDG_RUNTIME_DIR/pulse/native}"
export PIPEWIRE_RUNTIME_DIR="${PIPEWIRE_RUNTIME_DIR:-$XDG_RUNTIME_DIR}"
export XDG_RUNTIME_DIR="$dir/run"
mkdir -m 700 "$XDG_RUNTIME_DIR"
# Adresa sběrnice plochy zděděná z prostředí by oddělení obešla.
unset AT_SPI_BUS_ADDRESS
# Aktivace služeb přes systemd v izolované relaci selže, spouští se ručně.
/usr/libexec/dconf-service >"$dir/dconf.log" 2>&1 &
pids+=("$!")
sleep 0.3
dconf write /org/gnome/desktop/interface/toolkit-accessibility true
# „Přečíst vše“ po načtení stránky: během něj Orca změny fokusu ignoruje.
dconf write /org/gnome/orca/default/document/say-all-on-load false

/usr/libexec/at-spi-bus-launcher --launch-immediately >"$dir/atspi.log" 2>&1 &
pids+=("$!")
sleep 0.5
/usr/libexec/at-spi2-registryd >>"$dir/atspi.log" 2>&1 &
pids+=("$!")
sleep 0.5
if ! compgen -G "$XDG_RUNTIME_DIR/at-spi/bus*" >/dev/null; then
  echo "relace.sh: sběrnice AT-SPI nevznikla v adresáři relace, Orca by četla i cizí okna" >&2
  exit 1
fi

gnome-shell --headless --no-x11 --wayland-display "$disp" \
  --virtual-monitor 1920x1080 >"$dir/shell.log" 2>&1 &
pids+=("$!")
for _ in $(seq 1 50); do
  [[ -S "$XDG_RUNTIME_DIR/$disp" ]] && break
  sleep 0.2
done
if [[ ! -S "$XDG_RUNTIME_DIR/$disp" ]]; then
  echo "relace.sh: gnome-shell nenaběhl" >&2
  tail -5 "$dir/shell.log" >&2
  exit 1
fi

export WAYLAND_DISPLAY="$disp" CTECKA_RELACE=1
unset DISPLAY
"$@"
