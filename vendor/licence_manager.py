#!/usr/bin/env python3
"""KARE ULM Vendor Licence Manager (VENDOR-ONLY, never install on lab PCs).

The signing private key lives only here, on the vendor computer, and
must NEVER be committed to the repository or copied to a university PC.
University backends embed only the public key (LICENCE_PUBLIC_KEY) and
verify .ulic licence files offline.

Usage:
  python vendor/licence_manager.py keygen --out-dir vendor-keys
  python vendor/licence_manager.py issue \
      --private-key vendor-keys/private.pem \
      --installation-id inst_... --lab-id lab-01 \
      --months 6 --max-computers 60 --out licence.ulic
  python vendor/licence_manager.py suspend \
      --private-key vendor-keys/private.pem \
      --installation-id inst_... --lab-id lab-01 \
      --license-id LIC-... --out suspend.ulic
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import uuid
from calendar import monthrange
from datetime import datetime, timezone
from pathlib import Path


def canonical_bytes(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def add_months(value: datetime, months: int) -> datetime:
    total = (value.year * 12 + (value.month - 1)) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def load_private_key(pem_bytes: bytes):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    return load_pem_private_key(pem_bytes, password=None)


def load_public_key(raw_b64: str):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    return Ed25519PublicKey.from_public_bytes(base64.b64decode(raw_b64))


def sign_payload(payload: dict, private_key) -> dict:
    signature = private_key.sign(canonical_bytes(payload))
    return {
        "algorithm": "Ed25519",
        "payload": payload,
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def verify_envelope(envelope: dict, public_key_b64: str) -> bool:
    """Raise ValueError if the envelope is invalid or mis-signed."""
    if envelope.get("algorithm") != "Ed25519":
        raise ValueError("Unsupported licence algorithm (expected Ed25519)")
    payload = envelope.get("payload")
    signature_b64 = envelope.get("signature")
    if not isinstance(payload, dict) or not signature_b64:
        raise ValueError("Licence file is missing payload or signature")
    public_key = load_public_key(public_key_b64)
    try:
        signature = base64.b64decode(signature_b64, validate=True)
        public_key.verify(signature, canonical_bytes(payload))
    except Exception as exc:
        raise ValueError("Licence signature verification failed") from exc
    return True


def build_payload(
    *,
    installation_id: str,
    lab_id: str,
    kind: str = "issue",
    license_id: str | None = None,
    starts_at: datetime | None = None,
    months: int = 6,
    expires_at: datetime | None = None,
    max_computers: int = 0,
    features: list[str] | None = None,
    supersedes: str | None = None,
) -> dict:
    now = datetime.now(timezone.utc)
    starts = starts_at or now
    expires = expires_at or add_months(starts, months)
    payload = {
        "license_id": license_id or f"LIC-{uuid.uuid4().hex[:12].upper()}",
        "kind": kind,
        "installation_id": installation_id,
        "lab_id": lab_id,
        "issued_at": now.isoformat(),
        "starts_at": starts.isoformat(),
        "expires_at": expires.isoformat(),
        "max_computers": int(max_computers or 0),
        "features": list(features or []),
    }
    if supersedes:
        payload["supersedes_licence_id"] = supersedes
    return payload


def cmd_keygen(args) -> int:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    private_key = Ed25519PrivateKey.generate()
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    (out_dir / "private.pem").write_bytes(private_pem)
    (out_dir / "public.b64").write_text(base64.b64encode(public_raw).decode("ascii") + "\n", encoding="ascii")
    print(f"Private key (KEEP SECRET, never commit): {out_dir / 'private.pem'}")
    print(f"Public key file: {out_dir / 'public.b64'}")
    print(f"LICENCE_PUBLIC_KEY={base64.b64encode(public_raw).decode('ascii')}")
    return 0


def _load_key(path: str):
    return load_private_key(Path(path).read_bytes())


def _write_envelope(envelope: dict, out: str) -> None:
    Path(out).write_text(json.dumps(envelope, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Licence written: {out} (license_id={envelope['payload']['license_id']}, kind={envelope['payload']['kind']})")


def cmd_issue(args) -> int:
    starts = datetime.fromisoformat(args.starts) if args.starts else None
    if starts is not None and starts.tzinfo is None:
        starts = starts.replace(tzinfo=timezone.utc)
    expires = datetime.fromisoformat(args.expires) if args.expires else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    payload = build_payload(
        installation_id=args.installation_id,
        lab_id=args.lab_id,
        kind=args.kind,
        license_id=args.license_id,
        starts_at=starts,
        months=args.months,
        expires_at=expires,
        max_computers=args.max_computers,
        features=[f.strip() for f in (args.features or "").split(",") if f.strip()],
        supersedes=args.supersedes,
    )
    _write_envelope(sign_payload(payload, _load_key(args.private_key)), args.out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kare-ulm-licence-manager", description="KARE ULM Vendor Licence Manager")
    sub = parser.add_subparsers(dest="command", required=True)

    p_keygen = sub.add_parser("keygen", help="Generate a vendor Ed25519 keypair")
    p_keygen.add_argument("--out-dir", default="vendor-keys")
    p_keygen.set_defaults(func=cmd_keygen)

    for name, kind in (("issue", "issue"), ("renew", "renew"), ("suspend", "suspend"), ("revoke", "revoke")):
        p = sub.add_parser(name, help=f"Issue a signed {kind} licence file")
        p.add_argument("--private-key", required=True)
        p.add_argument("--installation-id", required=True)
        p.add_argument("--lab-id", required=True)
        p.add_argument("--license-id", default=None)
        p.add_argument("--starts", default=None, help="ISO start datetime (default now)")
        p.add_argument("--expires", default=None, help="ISO expiry datetime (default starts + --months)")
        p.add_argument("--months", type=int, default=6)
        p.add_argument("--max-computers", type=int, default=0, help="0 = unlimited")
        p.add_argument("--features", default="", help="Comma-separated feature names")
        p.add_argument("--supersedes", default=None, help="Previous license_id this file supersedes")
        p.add_argument("--out", required=True)
        p.set_defaults(func=cmd_issue, kind=kind)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
