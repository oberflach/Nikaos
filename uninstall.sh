#!/usr/bin/env bash
# Remet les fichiers officiels et retire l'application (le dossier va à la corbeille).
set -uo pipefail
data="${XDG_DATA_HOME:-$HOME/.local/share}"
conf="${XDG_CONFIG_HOME:-$HOME/.config}"
root="$data/nika-mode"
python3 "$root/engine.py" off || { echo "Les fichiers officiels n'ont pas été remis : rien n'est retiré." >&2; exit 1; }
[ -n "${MODES_NO_SHELL:-}" ] && exit 0
serpantinum plugin remove oberflach.nikamode 2>/dev/null
systemctl --user disable --now nika-mode.path nika-mode.service 2>/dev/null
rm -f "$conf/systemd/user/nika-mode."{path,service} "$HOME/.local/bin/nika-mode" \
      "$data/applications/nika-mode.desktop"
gio trash "$root" || mv "$root" "$root.retire-$(date +%s)"
echo "Application retirée."
