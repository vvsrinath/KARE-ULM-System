from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from student_client import __version__
from student_client.api_client import ApiError, ClientApi
from student_client.config import ConfigError, config_path, load_config, normalize_server_url, save_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kare-ulm-student",
        description="KARE ULM student desktop client",
    )
    parser.add_argument("--version", action="version", version=f"KARE ULM Student Client {__version__}")
    parser.add_argument("--server", help="Save this lab server URL, for example http://lab-pc:8000")
    parser.add_argument("--config", help="Use a specific configuration file instead of the default")
    parser.add_argument("--reset-config", action="store_true", help="Delete the local configuration and exit")
    parser.add_argument("--check", action="store_true", help="Check the server connection and exit")
    parser.add_argument("--kiosk", action="store_true", help="Start fullscreen (supervised kiosk launch)")
    parser.add_argument("--cert", default="", help="Path to the faculty server certificate (HTTPS pinning)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    target = Path(args.config).expanduser() if args.config else config_path()

    try:
        if args.reset_config:
            if target.exists():
                target.unlink()
            print(f"Configuration removed: {target}")
            if not args.server and not args.check:
                return 0

        config = load_config(target)

        if args.cert:
            config.server_cert_path = args.cert
            save_config(config, target)
            print(f"Server certificate saved: {config.server_cert_path}")
            if not args.server and not args.check:
                return 0

        if args.server:
            config.server_url = normalize_server_url(args.server)
            save_config(config, target)
            print(f"Lab server saved: {config.server_url}")
            if not args.check:
                return 0

        if args.check:
            if not config.server_url:
                print("No lab server is configured. Run the app or pass --server.", file=sys.stderr)
                return 2
            with ClientApi(config.server_url, cert_path=config.server_cert_path or None) as api:
                health = api.health()
                client_config = api.config()
            print(
                json.dumps(
                    {
                        "status": health.get("status"),
                        "service": health.get("service"),
                        "lab_id": client_config.get("lab_id"),
                        "software_name": client_config.get("software_name"),
                        "enrollment_code_required": client_config.get("enrollment_code_required"),
                    },
                    indent=2,
                )
            )
            return 0 if health.get("status") == "ok" else 1

        from student_client.app import run_app

        return run_app(target, kiosk=args.kiosk)

    except (ApiError, ConfigError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
