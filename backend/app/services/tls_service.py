"""Local TLS certificate management for the faculty server.

Generates a self-signed certificate on the faculty PC (stored beside
the lab data, never in source), records enable/disable in application
settings, and exposes fingerprint/SAN info for display and for student
PC certificate pinning (copy `server.crt` to student PCs and select it
in the student client setup, or trust it in the browser once).

HTTP remains the default; HTTPS is opt-in (Admin page -> enable ->
restart faculty server). The packaged launcher reads the DB setting at
startup and serves HTTPS on the same port when enabled.
"""

from __future__ import annotations

import ipaddress
import os
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.system import AuditLog
from app.security.auth import as_utc
from app.services import settings_service

CERT_FILENAME = "server.crt"
KEY_FILENAME = "server.key"


def cert_paths() -> tuple[Path, Path]:
    base = Path(settings.tls_dir)
    if not base.is_absolute():
        base = (Path.cwd() / base).resolve()
    return base / CERT_FILENAME, base / KEY_FILENAME


def _san_values() -> tuple[list[str], list[str]]:
    dns_names = ["localhost"]
    hostname = (settings.lab_server_hostname or "").strip() or socket.gethostname()
    if hostname and hostname not in dns_names:
        dns_names.append(hostname)
    ips = ["127.0.0.1"]
    try:
        for _family, _type, _proto, _canon, sockaddr in socket.getaddrinfo(socket.gethostname(), None):
            ip = str(sockaddr[0])
            try:
                ipaddress.ip_address(ip)
            except ValueError:
                continue
            if ip not in ips and ":" not in ip:
                ips.append(ip)
    except OSError:
        pass
    return dns_names, ips


def generate_certificate() -> tuple[Path, Path]:
    """Create a self-signed server certificate + key in tls_dir."""
    cert_path, key_path = cert_paths()
    cert_path.parent.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dns_names, ips = _san_values()
    now = datetime.now(timezone.utc)
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "KARE ULM Faculty Server"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Kalasalingam Academy of Research and Education (KARE)"),
        ]
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=825))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName(d) for d in dns_names]
                + [x509.IPAddress(ipaddress.ip_address(ip)) for ip in ips]
            ),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .sign(private_key, hashes.SHA256())
    )
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    key_path.write_bytes(key_pem)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass
    return cert_path, key_path


def load_certificate_info() -> dict | None:
    cert_path, key_path = cert_paths()
    if not cert_path.exists() or not key_path.exists():
        return None
    try:
        certificate = x509.load_pem_x509_certificate(cert_path.read_bytes())
    except Exception:
        return None
    fingerprint = certificate.fingerprint(hashes.SHA256()).hex()
    sans: list[str] = []
    try:
        san_ext = certificate.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        for name in san_ext.value:
            sans.append(str(name.value))
    except Exception:
        pass
    return {
        "fingerprint_sha256": fingerprint,
        "fingerprint_display": ":".join(fingerprint[i:i + 2].upper() for i in range(0, len(fingerprint), 2)),
        "subject": certificate.subject.rfc4514_string(),
        "not_valid_after": as_utc(certificate.not_valid_after).isoformat() if certificate.not_valid_after.tzinfo else certificate.not_valid_after.replace(tzinfo=timezone.utc).isoformat(),
        "sans": sans,
        "certificate_present": True,
    }


def effective_tls_enabled(db: Session) -> bool:
    stored = settings_service.get_setting(db, "tls_enabled")
    if isinstance(stored, bool):
        return stored
    return bool(settings.tls_enabled)


def tls_status(db: Session) -> dict:
    info = load_certificate_info()
    enabled = effective_tls_enabled(db)
    return {
        "enabled": enabled,
        "configured": bool(info),
        "serve_https_on_restart": bool(enabled and info),
        "fingerprint_sha256": info["fingerprint_sha256"] if info else None,
        "fingerprint_display": info["fingerprint_display"] if info else None,
        "not_valid_after": info["not_valid_after"] if info else None,
        "sans": info["sans"] if info else [],
        "certificate_path": str(cert_paths()[0]),
    }


def enable_tls(db: Session, *, actor_id: str | None) -> dict:
    info = load_certificate_info()
    expired = False
    if info:
        try:
            expiry = datetime.fromisoformat(info["not_valid_after"])
            expired = as_utc(expiry) <= datetime.now(timezone.utc)
        except Exception:
            expired = True
    if not info or expired:
        generate_certificate()
    settings_service.set_setting(db, "tls_enabled", True, updated_by=actor_id)
    expanded = tls_status(db)
    db.add(
        AuditLog(
            actor_id=actor_id,
            action="tls_enabled",
            entity_type="tls",
            entity_id=None,
            details=f"fingerprint={expanded.get('fingerprint_sha256')}",
        )
    )
    db.commit()
    return expanded


def disable_tls(db: Session, *, actor_id: str | None) -> dict:
    settings_service.set_setting(db, "tls_enabled", False, updated_by=actor_id)
    db.add(
        AuditLog(
            actor_id=actor_id,
            action="tls_disabled",
            entity_type="tls",
            entity_id=None,
            details="certificate files retained on disk",
        )
    )
    db.commit()
    return tls_status(db)
