#!/usr/bin/env bash
# One-click start for the faculty PC (Linux dev/lab use): starts the backend
# (which also serves the built PWA dashboard) if not already running, waits
# for health, then opens the dashboard. No npm needed if dist/ exists.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_DIR="${REPO_ROOT}/backend"
PORT="${KARE_ULM_PORT:-8000}"

if curl -fsS "http://127.0.0.1:${PORT}/api/v1/health" >/dev/null 2>&1; then
  echo "KARE ULM is already running."
else
  # Prefer a working .venv; fall back to system python + vendored .deps
  # (a stale/incomplete .venv without uvicorn must not be selected).
  if [ -x "${BACKEND_DIR}/.venv/bin/python" ] && "${BACKEND_DIR}/.venv/bin/python" -c "import uvicorn" >/dev/null 2>&1; then
    PYTHON="${BACKEND_DIR}/.venv/bin/python"; EXPORT_PATH=""
  else
    PYTHON="$(command -v python3)"; EXPORT_PATH="${BACKEND_DIR}/.deps"
  fi
  echo "Starting KARE ULM Faculty Server…"
  (cd "${BACKEND_DIR}" && PYTHONPATH=".:${EXPORT_PATH}" nohup "${PYTHON}" -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" >"${REPO_ROOT}/kare-ulm-server.log" 2>&1 &)
  for _ in $(seq 1 30); do
    curl -fsS "http://127.0.0.1:${PORT}/api/v1/health" >/dev/null 2>&1 && break
    sleep 1
  done
fi

curl -fsS "http://127.0.0.1:${PORT}/api/v1/health" >/dev/null
echo "KARE ULM dashboard: http://127.0.0.1:${PORT}/  (install it as a PWA app from the browser)"
command -v xdg-open >/dev/null 2>&1 && (timeout 5 xdg-open "http://127.0.0.1:${PORT}/" >/dev/null 2>&1 &) || true
