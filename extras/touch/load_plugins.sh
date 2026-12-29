#!/usr/bin/env bash
# Loads the hyprgrass plugin (touchscreen gestures) at session start, then
# reloads the config so the guarded blocks of gestures.lua get registered.
# hyprgrass only loads into the Hyprland version it was compiled against:
# rebuild it after each Hyprland update.

PLUGIN="$HOME/.local/share/nikaos-touch/hyprgrass.so"

[ -r "$PLUGIN" ] || exit 0
hyprctl plugin list 2>/dev/null | grep -q hyprgrass && exit 0

# `hyprctl plugin load` exits 0 even when it fails, so check the list instead.
hyprctl plugin load "$PLUGIN" >/dev/null 2>&1
if ! hyprctl plugin list 2>/dev/null | grep -q hyprgrass; then
    notify-send -u critical "Gestes tactiles désactivés" \
        "hyprgrass ne se charge pas : à recompiler après la mise à jour de Hyprland."
    exit 1
fi
hyprctl reload >/dev/null 2>&1
