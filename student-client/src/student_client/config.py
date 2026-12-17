from __future__ import annotations

import json
import os
import platform
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from student_client import __version__
from student_client.device_identity import local_device_name, new_device_id

CONFIG_ENV = "KARE_ULM_STUDENT_CONFIG"
SERVER_ENV = "KARE_ULM_SERVER_URL"
APP_DIR_NAME = "KARE ULM"
CONFIG_FILE_NAME = "student-client.json"
DEFAULT_PORT = 8000
DEFAULT_POLL_SECONDS = 15
_DEVICE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


class ConfigError(Exception):
    """Raised when the local student-client configuration is invalid or unreadable."""


@dataclass
class ClientConfig:
    server_url: str = ""
    device_id: str = field(default_factory=new_device_id)
    device_name: str = field(default_factory=local_device_name)
    lab_id: str = ""
    poll_interval_seconds: int = DEFAULT_POLL_SECONDS
    app_version: str = __version__
    student_register_no: str = ""
    student_token: str = ""
    server_cert_path: str = ""

    @property
    def is_configured(self) -> bool:
        return bool(self.server_url)


def app_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    path = base / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    override = os.environ.get(CONFIG_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    return app_data_dir() / CONFIG_FILE_NAME


def log_path() -> Path:
    return app_data_dir() / "student-client.log"


def normalize_server_url(raw: str) -> str:
    value = raw.strip()
    if not value:
        return ""
    if "://" not in value:
        value = f"http://{value}"
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ConfigError("Enter a valid server address, for example lab-pc or 192.168.1.10:8000")
    if any(ch.isspace() for ch in parts.netloc) or not parts.hostname:
        raise ConfigError("The server address cannot contain spaces")
    try:
        parts.port
    except ValueError as exc:
        raise ConfigError("The server URL has an invalid port") from exc
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))


def split_server_url(url: str) -> tuple[str, int, bool]:
    parts = urlsplit(normalize_server_url(url))
    try:
        port = parts.port or DEFAULT_PORT
    except ValueError as exc:
        raise ConfigError("The saved server URL has an invalid port") from exc
    return parts.hostname or "", port, parts.scheme == "https"


def build_server_url(host: str, port: int, use_https: bool = False) -> str:
    host = host.strip()
    if not host:
        raise ConfigError("Enter the lab server computer name or IP address")
    if "://" in host:
        return normalize_server_url(host)
    if not 1 <= int(port) <= 65535:
        raise ConfigError("Port must be between 1 and 65535")
    scheme = "https" if use_https else "http"
    return normalize_server_url(f"{scheme}://{host}:{int(port)}")


def load_config(path: Path | None = None) -> ClientConfig:
    target = path or config_path()
    if not target.exists():
        config = ClientConfig()
        env_server = os.environ.get(SERVER_ENV, "").strip()
        if env_server:
            config.server_url = normalize_server_url(env_server)
        return config

    try:
        raw = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Cannot read configuration at {target}: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Configuration at {target} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"Configuration at {target} must contain a JSON object")

    device_id = str(data.get("device_id") or "")
    if not _DEVICE_ID_RE.match(device_id):
        device_id = new_device_id()

    try:
        poll = int(data.get("poll_interval_seconds", DEFAULT_POLL_SECONDS))
    except (TypeError, ValueError):
        poll = DEFAULT_POLL_SECONDS
    poll = max(5, min(poll, 300))

    return ClientConfig(
        server_url=normalize_server_url(str(data.get("server_url") or "")),
        device_id=device_id,
        device_name=str(data.get("device_name") or "").strip() or local_device_name(),
        lab_id=str(data.get("lab_id") or ""),
        poll_interval_seconds=poll,
        app_version=str(data.get("app_version") or __version__),
        student_register_no=str(data.get("student_register_no") or "").strip(),
        student_token=str(data.get("student_token") or "").strip(),
        server_cert_path=str(data.get("server_cert_path") or "").strip(),
    )


def save_config(config: ClientConfig, path: Path | None = None) -> Path:
    target = path or config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    config.server_url = normalize_server_url(config.server_url)
    tmp = target.with_name(f"{target.name}.tmp")
    tmp.write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")
    os.replace(tmp, target)
    try:
        target.chmod(0o600)
    except OSError:
        pass
    return target
