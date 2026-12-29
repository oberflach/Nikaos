#!/usr/bin/env bash
# Point d'arrivée de l'ancien installateur de Nikaos 2 : rien n'est fait sans accord.
set -euo pipefail
ref="${NIKAOS_REF:-master}"
cat <<'MSG'

Nikaos a été entièrement refait : c'est maintenant Nika Mode, une application de « modes »
posée sur le Serpantinum officiel. Ton Nikaos actuel n'est pas modifié par ce message.
Explications : https://github.com/oberflach/Nikaos
MSG
{ exec 3</dev/tty; } 2>/dev/null || { echo "Aucun terminal : rien n'est changé."; exit 0; }
read -rp "Installer Nika Mode maintenant ? [o/N] " answer <&3 || answer=""
[[ "$answer" =~ ^[oOyY] ]] || { echo "Rien n'est changé."; exit 0; }
curl -fsSL "https://raw.githubusercontent.com/oberflach/Nikaos/$ref/install/get.sh" | NIKAOS_REF="$ref" bash
