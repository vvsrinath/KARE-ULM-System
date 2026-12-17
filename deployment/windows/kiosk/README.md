# KARE ULM student kiosk (Windows)

The student client can run as a locked-down kiosk on lab PCs. What is
possible depends on the Windows **edition** — KARE ULM never forces
unsupported settings:

| Edition | Mode | What happens |
|---|---|---|
| Education / Enterprise / Server | **Shell Launcher** | Student exe replaces the shell for the dedicated student account; optional AppLocker allowlist for practical apps (MATLAB, Python IDE, …). |
| Pro | **App-only (supervised)** | No shell replacement for an unpackaged Win32 exe (Assigned Access support cannot be assumed). Optional Startup shortcut launches the exe fullscreen (`--kiosk`). |
| Home / unknown | **App-only** | No kiosk OS changes at all; the incompatibility is logged. |

## Compatibility matrix

| Windows edition | Shell Launcher | Assigned Access | KARE ULM behaviour |
|---|---|---|---|
| 11/10 Education | Available (feature) | Optional | Shell Launcher mode |
| 11/10 Enterprise | Available (feature) | Optional | Shell Launcher mode |
| Server 2016+ | Server-EmbeddedShellLauncher | n/a | Shell Launcher mode |
| 11/10 Pro | Not available | Build-dependent; unpackaged Win32 not assumed | App-only supervised |
| 11/10 Home | Not available | Not supported | App-only, logged |

## Files

- `KARE-ULM-Kiosk.psm1` — PowerShell module:
  `Get-KAREULMKioskPlan`, `New-KAREULMAppLockerPolicy`,
  `Install-KAREULMKiosk`, `Remove-KAREULMKiosk`,
  `Set-KAREULMShellLauncher` (guarded, verify + rollback).
- `Install-KioskFromInstaller.ps1` — installer wrapper with logging
  (`%LOCALAPPDATA%\KARE ULM\kiosk-install.log`).
- `kiosk_logic.py` — pure decision logic mirrored by the module and
  unit-tested on any OS (`deployment/windows/kiosk/tests`).

## Safe order of operations (do this on a VM first!)

1. **Plan only** (no changes):
   ```powershell
   Import-Module .\KARE-ULM-Kiosk.psm1
   Get-KAREULMKioskPlan -ExePath "C:\path\KARE ULM Student Client.exe"
   ```
2. **Supervised mode** (safe everywhere, reversible):
   ```powershell
   $pw = Read-Host 'Student password' -AsSecureString
   Install-KAREULMKiosk -ExePath "C:\path\KARE ULM Student Client.exe" -StudentPassword $pw
   ```
   Creates the dedicated standard account `KAREStudent` (if missing) and
   a Startup shortcut launching the exe with `--kiosk` (fullscreen).
3. **AppLocker allowlist** (generates XML; apply only after review):
   ```powershell
   Install-KAREULMKiosk -ExePath ... -Allowlist @('C:\Apps\MATLAB.exe','C:\Python312\python.exe') -ApplyAppLocker
   ```
   The current effective policy is backed up first
   (`%TEMP%\kare-ulm-applocker-backup.xml`).
4. **Shell Launcher** (Education/Enterprise/Server only, VM-tested image):
   ```powershell
   Install-KAREULMKiosk -ExePath ... -ConfigureShellLauncher -ConfirmGlobalShell
   ```
   Sets the custom shell through the `CIM_ShellLauncher` WMI API,
   reads it back to verify, and rolls back to `explorer.exe` on
   mismatch. `-ConfirmGlobalShell` is required because the custom
   shell also affects other accounts until per-user lists are
   configured — **test sign-in for both the student and an
   administrator account before rolling out to a lab.**

## Rollback

```powershell
Import-Module .\KARE-ULM-Kiosk.psm1
Remove-KAREULMKiosk -RestoreAppLockerBackup "$env:TEMP\kare-ulm-applocker-backup.xml"
# optional, only if the account itself must go:
Remove-KAREULMKiosk -RemoveStudentUser
```

## Installer integration

The student installer (`kare-ulm-student.iss`) has an unchecked
**"Configure student kiosk"** task. When ticked, it runs
`Install-KioskFromInstaller.ps1` with the **safe supervised defaults**
(no global shell replacement, no AppLocker enforcement) and logs to
`%LOCALAPPDATA%\KARE ULM\kiosk-install.log`.

## Honest limitations

- Real Shell Launcher/WMI and AppLocker enforcement can only be
  verified on real Windows Education/Enterprise machines or VMs;
  Linux CI tests the decision logic and script generation, and the
  GitHub Windows workflow parses every script and smoke-tests the
  plan functions.
- A local administrator with physical access can always undo kiosk
  settings; KARE ULM does not claim tamper-proofing.
- Pro/Home PCs remain supervised app-only by design.
