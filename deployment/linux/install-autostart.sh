#!/usr/bin/env bash
# Installs a systemd *user* service so KARE ULM starts automatically when
# this faculty PC/user logs in, and restarts it if it ever exits.
# Dashboard is served by the backend itself (built PWA) - no npm needed at run time.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
BACKEND_DIR="${REPO_ROOT}/backend"

if [ -x "${BACKEND_DIR}/.venv/bin/python" ]; then
  PYTHON="${BACKEND_DIR}/.venv/bin/python"
elif [ -d "${BACKEND_DIR}/.deps" ]; then
  PYTHON="$(command -v python3)"
else
  echo "No backend environment found. Create backend/.venv (see README) once, then re-run." >&2
  exit 1
fi

UNIT_DIR="${HOME}/.config/systemd/user"
mkdir -p "${UNIT_DIR}"
sed -e "s|__KARE_ULM_USER__|${USER}|g" \
    -e "s|__KARE_ULM_BACKEND_DIR__|${BACKEND_DIR}|g" \
    -e "s|__KARE_ULM_PYTHON__|${PYTHON}|g" \
    "${SCRIPT_DIR}/kare-ulm.service" > "${UNIT_DIR}/kare-ulm.service"

systemctl --user daemon-reload
systemctl --user enable --now kare-ulm.service
loginctl enable-linger "${USER}" 2>/dev/null || true

echo "KARE ULM will start automatically on login/boot."
echo "Dashboard (install as PWA): http://127.0.0.1:8000/"
echo "Logs: journalctl --user -u kare-ulm.service -f"
