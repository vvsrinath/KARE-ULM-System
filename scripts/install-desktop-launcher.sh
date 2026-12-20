#!/usr/bin/env bash
# Installs a double-clickable "KARE ULM (Test Server)" desktop launcher
# for THIS machine (absolute paths are generated here, not committed).
# The launcher starts the local backend (existing kare_ulm.db) and
# opens the dashboard in the default browser.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
START_SCRIPT="${REPO_ROOT}/scripts/start-kare-ulm-linux.sh"
chmod +x "${START_SCRIPT}"

DESKTOP_DIR="${XDG_DESKTOP_DIR:-${HOME}/Desktop}"
mkdir -p "${DESKTOP_DIR}"
TARGET="${DESKTOP_DIR}/KARE-ULM.desktop"

cat > "${TARGET}" <<EOF
[Desktop Entry]
Type=Application
Name=KARE ULM (Test Server)
Comment=Start the local KARE ULM test server and open the dashboard
Exec="${START_SCRIPT}"
Icon=network-server
Terminal=true
Categories=Utility;
EOF
chmod +x "${TARGET}"

echo "Desktop launcher installed: ${TARGET}"
echo "Double-click 'KARE ULM (Test Server)' on the desktop to start."
echo "Then sign in at http://127.0.0.1:8000 (Administrator side, username pre-filled)."
