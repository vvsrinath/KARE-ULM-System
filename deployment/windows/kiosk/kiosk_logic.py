"""Windows kiosk compatibility decisions for KARE ULM Student.

Pure logic shared with the PowerShell module in this folder
(``KARE-ULM-Kiosk.psm1`` mirrors ``plan_kiosk``). Real OS enforcement
(Shell Launcher WMI, AppLocker, account creation) happens in PowerShell
on Windows and must be verified on a real Windows VM; this module only
*decides* which mode is appropriate for a given Windows edition so the
installer never forces unsupported settings.

Modes:
- ``shell_launcher``: Education/Enterprise/Server — replace the shell
  for the dedicated student account with the student exe (Shell
  Launcher), optionally with an AppLocker allowlist.
- ``app_only``: Home / unknown / Pro-without-verified-support — no OS
  shell replacement. The app is installed normally; an optional
  supervised startup shortcut (``--kiosk`` fullscreen) may be placed in
  the student account's Startup folder, which is *not* a lockdown.
"""

from __future__ import annotations

from dataclasses import dataclass, field


def normalize_edition(caption: str | None) -> str:
    """Map an OS caption/ProductName to education|enterprise|pro|home|server|unknown."""
    text = (caption or "").strip().lower()
    if not text:
        return "unknown"
    if "education" in text:
        return "education"
    if "enterprise" in text:
        return "enterprise"
    if "server" in text:
        return "server"
    if "home" in text:
        return "home"
    if "pro" in text or "professional" in text:
        return "pro"
    return "unknown"


@dataclass
class KioskPlan:
    edition: str
    mode: str  # shell_launcher | app_only
    supported: bool
    requires_admin: bool
    exe_name: str
    student_user: str
    allowlist: list[str] = field(default_factory=list)
    reason: str = ""
    steps: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "edition": self.edition,
            "mode": self.mode,
            "supported": self.supported,
            "requires_admin": self.requires_admin,
            "exe_name": self.exe_name,
            "student_user": self.student_user,
            "allowlist": list(self.allowlist),
            "reason": self.reason,
            "steps": list(self.steps),
            "warnings": list(self.warnings),
        }


def plan_kiosk(
    edition_caption: str | None,
    *,
    exe_name: str = "KARE ULM Student Client.exe",
    student_user: str = "KAREStudent",
    allowlist: list[str] | tuple[str, ...] = (),
    shell_launcher_available: bool | None = None,
    assigned_access_available: bool | None = None,
    packaged: bool = False,
) -> dict:
    """Return the kiosk plan for one Windows edition.

    ``shell_launcher_available=None`` means "not probed": Education /
    Enterprise / Server are treated as capable (the feature ships with
    those editions and the installer enables/verifies it), while Pro is
    never assumed capable for an unpackaged Win32 exe.
    """
    edition = normalize_edition(edition_caption)
    allow = [str(p) for p in allowlist if str(p).strip()]
    warnings: list[str] = []

    if edition in {"education", "enterprise", "server"}:
        steps = [
            "Create/verify the dedicated standard student account (never an administrator).",
            "Enable the Embedded Shell Launcher feature and verify it is present.",
            "Set the student exe as the custom shell for the student account; verify by reading it back.",
        ]
        if allow:
            steps.append("Generate an AppLocker allowlist policy for the approved practical applications.")
        steps.append("Verify sign-in as the student lands in the app; test rollback (restore explorer.exe).")
        if shell_launcher_available is False:
            steps.append("Shell Launcher feature was not detected: enable it, or fall back to supervised app-only mode.")
        return KioskPlan(
            edition=edition,
            mode="shell_launcher",
            supported=True,
            requires_admin=True,
            exe_name=exe_name,
            student_user=student_user,
            allowlist=allow,
            reason=f"{edition.title()} supports Shell Launcher for a custom Win32 shell.",
            steps=steps,
            warnings=warnings,
        ).to_dict()

    if edition == "pro":
        if packaged and assigned_access_available:
            return KioskPlan(
                edition=edition,
                mode="shell_launcher",
                supported=True,
                requires_admin=True,
                exe_name=exe_name,
                student_user=student_user,
                allowlist=allow,
                reason="Packaged app with verified Assigned Access support on this Pro build.",
                steps=[
                    "Create/verify the dedicated standard student account.",
                    "Configure Assigned Access for the packaged student app and verify sign-in.",
                    "Test rollback (remove Assigned Access account).",
                ],
                warnings=warnings,
            ).to_dict()
        warnings.append(
            "Assigned Access on Pro builds may not support an unpackaged Win32 "
            "PySide6 exe; do not force shell replacement on Pro."
        )
        return KioskPlan(
            edition=edition,
            mode="app_only",
            supported=False,
            requires_admin=False,
            exe_name=exe_name,
            student_user=student_user,
            allowlist=allow,
            reason="Pro: kiosk shell replacement is not assumed available for an unpackaged Win32 exe.",
            steps=[
                "Install the student app normally for the student account.",
                "Optional supervised mode: place a Startup shortcut launching the exe with --kiosk (fullscreen).",
                "Do not modify the Windows shell, Group Policy or AppLocker on Pro.",
            ],
            warnings=warnings,
        ).to_dict()

    if edition == "home":
        return KioskPlan(
            edition=edition,
            mode="app_only",
            supported=False,
            requires_admin=False,
            exe_name=exe_name,
            student_user=student_user,
            allowlist=allow,
            reason="Home edition has no Shell Launcher/Assigned Access kiosk support.",
            steps=[
                "Install the student app normally; make no kiosk OS changes.",
                "Log the incompatibility for the administrator.",
            ],
            warnings=["Windows Home cannot be kiosked; app-only supervised use only."],
        ).to_dict()

    return KioskPlan(
        edition=edition,
        mode="app_only",
        supported=False,
        requires_admin=False,
        exe_name=exe_name,
        student_user=student_user,
        allowlist=allow,
        reason="Unknown Windows edition: safe app-only mode (no OS changes).",
        steps=["Install the student app normally; make no kiosk OS changes."],
        warnings=warnings or ["Edition could not be identified; refusing to force kiosk settings."],
    ).to_dict()
