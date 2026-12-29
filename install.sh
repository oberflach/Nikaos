#!/usr/bin/env bash
# Installe l'application Nika Mode par-dessus un Serpantinum officiel.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
conf="${XDG_CONFIG_HOME:-$HOME/.config}"
root="$data/nika-mode"
base="$data/serpantinum"
stop() { echo "Installation arrêtée : $1" >&2; exit 1; }

[ -d "$base/current/src" ] || [ -d "$base/src" ] || stop "installe d'abord Serpantinum (https://github.com/ilyamiro/serpantinum)."
[ ! -e "$base/current" ] && [ -e "$base/bin/nikaos" ] && stop "ce PC est encore sur Nikaos 2 : installe d'abord le Serpantinum officiel (voir le README)."
[ -L "$base/src" ] && stop "les anciens modes Nikaos sont actifs : repasse d'abord sur Serpantinum officiel."
for tool in python3 git quickshell pgrep pkill; do command -v "$tool" >/dev/null || stop "il manque « $tool »."; done

mkdir -p "$root/modes"
cp -r "$here/engine.py" "$here/system.py" "$here/share.py" "$here/voice.py" "$here/ui" "$here/plugin" "$here/uninstall.sh" "$here/LICENSE.md" "$root/"
# Un mode fourni est remis à jour s'il n'a pas été touché depuis (l'IA a pu l'adapter à ce PC).
# Le socle, lui, est toujours remplacé.
cp "$here"/modes/*.md "$root/modes/"
python3 - "$here/modes" "$root" <<'PY'
import hashlib, json, shutil, sys
from pathlib import Path
new, root = Path(sys.argv[1]), Path(sys.argv[2])
def digest(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(folder)).encode() + b"\0" + p.read_bytes())
    return h.hexdigest()
record = root / "shipped.json"
shipped = json.loads(record.read_text()) if record.exists() else {}
for mode in sorted(p for p in new.iterdir() if p.is_dir()):
    target = root / "modes" / mode.name
    if target.exists() and mode.name != "socle" and digest(target) not in (shipped.get(mode.name), digest(mode)):
        print(f"Gardé tel quel (modifié sur ce PC) : {mode.name}")
        continue
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(mode, target, ignore=shutil.ignore_patterns("__pycache__"))
    shipped[mode.name] = digest(mode)
record.write_text(json.dumps(shipped))
PY
python3 "$root/engine.py" follow
# les modes déjà activés sont reposés avec leur nouvelle version
[ -n "${MODES_NO_SHELL:-}" ] || ! grep -q '"enabled": \[$' "$root/state.json" 2>/dev/null || python3 "$root/engine.py" recheck

[ -n "${MODES_NO_SHELL:-}" ] && exit 0   # essais : rien en dehors du dossier

mkdir -p "$HOME/.local/bin" "$data/applications"
chmod +x "$root/engine.py" "$root/uninstall.sh"
ln -sf "$root/engine.py" "$HOME/.local/bin/nika-mode"
cat > "$data/applications/nika-mode.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Nika Mode
Comment=Modes pour Serpantinum
Exec=python3 $root/engine.py open
Icon=preferences-system
Categories=Settings;
DESKTOP
# Après une mise à jour officielle, les modes sont reposés tout seuls.
if [ -d /run/systemd/system ]; then
mkdir -p "$conf/systemd/user"
cat > "$conf/systemd/user/nika-mode.service" <<UNIT
[Unit]
Description=Reposer les modes après une mise à jour de Serpantinum
[Service]
Type=oneshot
KillMode=process
ExecStart=/usr/bin/env python3 $root/engine.py follow
[Install]
WantedBy=default.target
UNIT
cat > "$conf/systemd/user/nika-mode.path" <<UNIT
[Unit]
Description=Surveiller les mises à jour de Serpantinum
[Path]
PathModified=$base
[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload
systemctl --user enable --now nika-mode.path nika-mode.service || echo "La surveillance n'a pas démarré : les modes seront reposés à l'ouverture de l'application."
else
    echo "Pas de systemd : après une mise à jour, les modes sont reposés à l'ouverture de l'application."
fi
for tool in wl-copy zenity notify-send; do
    command -v "$tool" >/dev/null || echo "Facultatif, absent : $tool (copier-coller, choix de fichier ou notifications)."
done

if serpantinum plugin link "$root/plugin"; then
    echo "Bouton : Paramètres > Barre > Modules, carte du menu, glisse « Nika Mode » vers « Affichés »."
else
    echo "Pas de bouton dans la barre (Serpantinum ou serpantinum-core trop ancien)."
fi
echo "Installé. Ouvre « Nika Mode » depuis le lanceur."
