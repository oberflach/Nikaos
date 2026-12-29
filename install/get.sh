#!/usr/bin/env bash
# Installe (ou met à jour) Nika Mode depuis la dernière release :
#   curl -fsSL https://raw.githubusercontent.com/oberflach/Nikaos/master/install/get.sh | bash
# NIKAOS_REF choisit un autre tag ou une branche.
set -euo pipefail

main() {
    local slug="oberflach/Nikaos" ref="${NIKAOS_REF:-}" data="${XDG_DATA_HOME:-$HOME/.local/share}" dir
    command -v pacman >/dev/null || { echo "Nika Mode est prévu pour Arch Linux et ses dérivées."; exit 1; }
    command -v git >/dev/null || { echo "Il manque git : sudo pacman -S git"; exit 1; }
    if [ ! -e "$data/serpantinum/current" ]; then
        echo "Nika Mode se pose sur le Serpantinum officiel. Installe-le d'abord :"
        echo "  curl -fsSL https://install.serpantinum.dev | bash"
        echo "puis relance cette commande."
        exit 1
    fi
    if [ -z "$ref" ]; then
        ref="$(curl -fsSL "https://api.github.com/repos/$slug/releases/latest" 2>/dev/null \
            | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n1)"
        ref="${ref:-master}"
    fi
    echo "Nika Mode : installation de $ref..."
    dir="$(mktemp -d)"
    trap "rm -rf '$dir'" EXIT
    git clone -q --depth 1 --branch "$ref" "https://github.com/$slug.git" "$dir/nika-mode"
    (cd "$HOME" && bash "$dir/nika-mode/install.sh")
}

main
