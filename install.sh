#!/usr/bin/env bash
# Instala sway-zona: enlaza los scripts en ~/.local/bin y añade los atajos a sway.
# Re-ejecutable sin riesgo. Uso: ./install.sh
set -euo pipefail

SRC="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
BIN="$HOME/.local/bin"
SWAYCFG="${XDG_CONFIG_HOME:-$HOME/.config}/sway"

# 1. Dependencias
falta=()
for c in grim slurp wl-copy notify-send python3 wtype; do command -v "$c" >/dev/null || falta+=("$c"); done
python3 -c 'import gi; gi.require_version("GtkLayerShell", "0.1")' 2>/dev/null || falta+=(gtk-layer-shell)
python3 -c 'import numpy, PIL' 2>/dev/null || falta+=(python-numpy python-pillow)
if ((${#falta[@]})); then
	echo "Faltan dependencias: ${falta[*]}"
	echo "En Arch:  sudo pacman -S --needed grim slurp wl-clipboard libnotify wtype gtk-layer-shell python-gobject python-cairo python-numpy python-pillow"
	echo
fi

# 2. Scripts
mkdir -p "$BIN"
for f in zona zona-marco zona-vigia; do
	chmod +x "$SRC/bin/$f"
	ln -sfn "$SRC/bin/$f" "$BIN/$f"
	echo "enlazado $BIN/$f -> $SRC/bin/$f"
done

# 3. Atajos de sway
if [[ -f $SWAYCFG/config ]]; then
	if grep -qE 'zona(\.conf| set| auto| off| paste)' "$SWAYCFG/config"; then
		echo "sway: tu config ya tiene atajos de zona, no la toco"
	else
		cp "$SRC/sway/zona.conf" "$SWAYCFG/zona.conf"
		cp "$SWAYCFG/config" "$SWAYCFG/config.bak-zona"
		printf '\ninclude %s/zona.conf\n' "$SWAYCFG" >>"$SWAYCFG/config"
		echo "sway: añadido 'include $SWAYCFG/zona.conf' (copia en config.bak-zona)"
	fi
	swaymsg reload >/dev/null 2>&1 && echo "sway recargado" || true
fi

echo "Listo. Mod+Alt+S para empezar."
