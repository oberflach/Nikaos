#!/usr/bin/env bash
# Publie un de tes modes sur le dépôt, avec une nouvelle version : tools/publier.sh <nom-du-mode>
set -euo pipefail
cd "$(dirname "$(realpath "$0")")/.."
modes="${XDG_DATA_HOME:-$HOME/.local/share}/nika-mode/modes"
id="${1:-}"
if [[ ! "$id" =~ ^[a-z0-9][a-z0-9-]*$ ]] || [ ! -f "$modes/$id/mode.json" ] || [ "$id" = socle ]; then
    echo "Usage : tools/publier.sh <nom-du-mode>. Modes présents sur ce PC :"
    ls -d "$modes"/*/ | xargs -n1 basename | grep -vx socle
    exit 1
fi
[ -z "$(git status --porcelain)" ] || { echo "Le dépôt a des changements non enregistrés."; exit 1; }
git pull -q --ff-only
# rien de personnel ne doit partir
if grep -rnIE "/home/[a-z]|$HOME|[A-Za-z0-9._%+-]+@(gmail|outlook|hotmail|proton)|sk-[A-Za-z0-9_-]{20}|ghp_[A-Za-z0-9]{20}|PRIVATE KEY" "$modes/$id"; then
    echo "Ces lignes ressemblent à des informations personnelles ou à des secrets : rien n'est publié."
    exit 1
fi
rm -rf "modes/$id"
cp -r "$modes/$id" "modes/$id"
find "modes/$id" -name __pycache__ -prune -exec rm -rf {} +
git add "modes/$id"
git diff --cached --quiet && { echo "Ce mode est déjà publié tel quel."; exit 0; }
git diff --cached --stat
IFS=. read -r major minor _ < version.txt
version="$major.$((minor + 1)).0"
name="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["name"])' "modes/$id/mode.json")"
read -rp "Publier « $name » en version $version, visible par tout le monde ? [o/N] " answer
[[ "$answer" =~ ^[oOyY] ]] || { git restore --staged --worktree "modes/$id" 2>/dev/null || { git rm -rq --cached "modes/$id"; rm -rf "modes/$id"; }; echo "Rien n'est publié."; exit 0; }
python3 - "$version" "$name" <<'PY'
import sys, time
from pathlib import Path
version, name = sys.argv[1:]
log = Path("CHANGELOG.md")
head, rest = log.read_text().split("\n## ", 1)
log.write_text(f"{head}\n## {version} — {time.strftime('%Y-%m-%d')}\n\n### Nouveautés\n- Mode « {name} ».\n\n## {rest}")
PY
echo "$version" > version.txt
git add CHANGELOG.md version.txt
git commit -qm "Nika Mode $version : $name"
git tag -a "v$version" -m "Nika Mode $version"
git push -q origin HEAD "v$version"
echo "Publié : version $version."
