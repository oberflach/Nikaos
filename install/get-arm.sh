#!/usr/bin/env bash
# Nikaos Linux (Android, ARM) reste sur la dernière version complète de Nikaos.
set -euo pipefail
curl -fsSL https://raw.githubusercontent.com/oberflach/Nikaos/v2.8.2/install/get-arm.sh | NIKAOS_REF="${NIKAOS_REF:-v2.8.2}" bash
