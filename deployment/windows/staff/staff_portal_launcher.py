"""KARE ULM Staff & Admin Portal launcher (tiny PyInstaller exe).

Double-clicking this opens the web portal on the Main Faculty PC in an
Edge/Chrome app window. It installs nothing and talks only to the
faculty server over the LAN:

1. Remembers the Main Faculty Server address on first launch
   (%LOCALAPPDATA%\\KARE_ULM_Staff\\server_url.txt; the legacy
   server.txt from the batch launcher is also honoured).
2. Health-checks the server before opening.
3. Launches Edge/Chrome with --app= so it feels like a desktop app.

No database or backend runs on the staff PC. Build with
build-staff-portal.ps1 (PyInstaller). Env overrides for scripts/CI:
KARE_ULM_STAFF_NO_PAUSE=1 (never show dialogs; exit 2 if unreachable
or unconfigured).
"""

import os
import subprocess
import sys
import urllib.request
import webbrowser

DEFAULT_SERVER_HOST = "__DEFAULT_SERVER_HOST__"
NO_PAUSE = bool(os.environ.get("KARE_ULM_STAFF_NO_PAUSE"))


def _config_dir() -> str:
    path = os.path.join(os.environ.get("LOCALAPPDATA", "."), "KARE_ULM_Staff")
    os.makedirs(path, exist_ok=True)
    return path


def _load_saved_url(cfg_dir: str) -> str:
    for name in ("server_url.txt", "server.txt"):
        path = os.path.join(cfg_dir, name)
        if os.path.exists(path):
            try:
                value = open(path, encoding="utf-8").read().strip()
            except OSError:
                value = ""
            if value:
                return value
    return ""


def _normalize(host: str) -> str:
    host = host.strip().rstrip("/")
    if host.startswith(("http://", "https://")):
        return host
    if ":" in host:
        return "http://" + host
    return "http://" + host + ":8000"


def _prompt_for_host() -> str:
    if NO_PAUSE:
        raise SystemExit(2)
    import tkinter as tk
    from tkinter import simpledialog

    root = tk.Tk()
    root.withdraw()
    try:
        host = simpledialog.askstring(
            "KARE ULM Staff & Admin Portal",
            "Enter Main Faculty Server PC Name or LAN IP:\n"
            "(Example: LAB1-SERVER or 192.168.1.10)",
        )
    finally:
        root.destroy()
    if not host:
        raise SystemExit(0)
    return _normalize(host)


def _server_reachable(url: str) -> bool:
    try:
        with urllib.request.urlopen(url + "/api/health", timeout=3) as response:
            return 200 <= response.status < 300
    except Exception:
        return False


def _open_portal(url: str) -> None:
    for browser in ("msedge.exe", "chrome.exe"):
        try:
            subprocess.Popen(["cmd", "/c", "start", "", browser, "--app=" + url], shell=False)
            return
        except Exception:
            continue
    webbrowser.open(url)


def main() -> int:
    cfg_dir = _config_dir()
    cfg_file = os.path.join(cfg_dir, "server_url.txt")
    url = _load_saved_url(cfg_dir)

    if not url and DEFAULT_SERVER_HOST:
        url = _normalize(DEFAULT_SERVER_HOST)
        with open(cfg_file, "w", encoding="utf-8") as fh:
            fh.write(url)

    if not url:
        url = _prompt_for_host()
        with open(cfg_file, "w", encoding="utf-8") as fh:
            fh.write(url)

    if not _server_reachable(url):
        if NO_PAUSE:
            print(f"Cannot reach Main Server at {url}")
            return 2
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        try:
            change = messagebox.askyesno(
                "Server Offline",
                f"Cannot reach Main Server at:\n{url}\n\n"
                "Click YES to change server address, or NO to open anyway.",
            )
        finally:
            root.destroy()
        if change:
            try:
                os.remove(cfg_file)
            except OSError:
                pass
            os.execl(sys.executable, sys.executable, *sys.argv)

    _open_portal(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
