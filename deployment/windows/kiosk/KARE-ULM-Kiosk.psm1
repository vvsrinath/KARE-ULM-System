<#
.SYNOPSIS
  KARE ULM student-PC kiosk helpers (Windows).

.DESCRIPTION
  Capability-aware kiosk configuration for the KARE ULM Student Client:

  * Windows Education / Enterprise / Server -> Shell Launcher mode
    (custom shell for the dedicated student account). The WMI
    SetCustomShell call is guarded behind -ConfigureShellLauncher AND
    -ConfirmGlobalShell, verifies by reading the setting back, and
    rolls back to explorer.exe on mismatch. TEST ON A WINDOWS VM FIRST.
  * Windows Pro -> app-only supervised mode by default (an unpackaged
    Win32 exe is not assumed to work with Assigned Access on Pro).
  * Windows Home / unknown -> app-only, NO operating-system changes.

  Apply functions use -WhatIf (SupportsShouldProcess). Nothing here
  runs without an explicit Install-KAREULMKiosk call from an elevated
  PowerShell session. See README.md in this folder.
#>

Set-StrictMode -Version Latest

function ConvertTo-KAREULMEditionKey {
    param([AllowNull()][string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return 'unknown' }
    $t = $Text.ToLowerInvariant()
    if ($t -match 'education') { return 'education' }
    if ($t -match 'enterprise') { return 'enterprise' }
    if ($t -match 'server') { return 'server' }
    if ($t -match 'home') { return 'home' }
    if ($t -match 'pro') { return 'pro' }
    return 'unknown'
}

function Get-KAREULMEditionCaption {
    try {
        $caption = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).Caption
        if ($caption) { return [string]$caption }
    } catch { }
    try {
        return [string](Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -Name ProductName -ErrorAction Stop).ProductName
    } catch { }
    return ''
}

function Test-KAREULMShellLauncherAvailable {
    foreach ($feature in @('Client-EmbeddedShellLauncher', 'Server-EmbeddedShellLauncher')) {
        try {
            $f = Get-WindowsOptionalFeature -Online -FeatureName $feature -ErrorAction Stop
            if ($f -and $f.State -eq 'Enabled') { return $true }
            if ($f) { return $false }
        } catch { }
    }
    return $null
}

function Get-KAREULMKioskPlan {
    param(
        [AllowNull()][string]$EditionCaption,
        [string]$ExePath = 'KARE ULM Student Client.exe',
        [string]$StudentUser = 'KAREStudent',
        [string[]]$Allowlist = @(),
        [object]$ShellLauncherAvailable = $null
    )
    if ($null -eq $EditionCaption) { $EditionCaption = Get-KAREULMEditionCaption }
    $edition = ConvertTo-KAREULMEditionKey -Text $EditionCaption
    $exeName = Split-Path $ExePath -Leaf
    $warnings = @()

    if ($edition -in @('education', 'enterprise', 'server')) {
        $steps = @(
            'Create/verify the dedicated standard student account (never an administrator).',
            'Enable the Embedded Shell Launcher feature and verify it is present.',
            'Set the student exe as the custom shell for the student account; verify by reading it back.'
        )
        if ($Allowlist.Count -gt 0) { $steps += 'Generate an AppLocker allowlist policy for the approved practical applications.' }
        $steps += 'Verify sign-in as the student lands in the app; test rollback (restore explorer.exe).'
        if ($ShellLauncherAvailable -eq $false) {
            $steps += 'Shell Launcher feature was not detected: enable it, or fall back to supervised app-only mode.'
        }
        return [PSCustomObject]@{
            Edition = $edition; EditionCaption = $EditionCaption; Mode = 'ShellLauncher'
            Supported = $true; RequiresAdmin = $true; ExeName = $exeName
            StudentUser = $StudentUser; Allowlist = $Allowlist
            Reason = "$edition supports Shell Launcher for a custom Win32 shell."
            Steps = $steps; Warnings = $warnings
        }
    }

    if ($edition -eq 'pro') {
        $warnings += 'Assigned Access on Pro builds may not support an unpackaged Win32 PySide6 exe; do not force shell replacement on Pro.'
        return [PSCustomObject]@{
            Edition = $edition; EditionCaption = $EditionCaption; Mode = 'AppOnly'
            Supported = $false; RequiresAdmin = $false; ExeName = $exeName
            StudentUser = $StudentUser; Allowlist = $Allowlist
            Reason = 'Pro: kiosk shell replacement is not assumed available for an unpackaged Win32 exe.'
            Steps = @(
                'Install the student app normally for the student account.',
                'Optional supervised mode: place a Startup shortcut launching the exe with --kiosk (fullscreen).',
                'Do not modify the Windows shell, Group Policy or AppLocker on Pro.'
            )
            Warnings = $warnings
        }
    }

    if ($edition -eq 'home') {
        return [PSCustomObject]@{
            Edition = $edition; EditionCaption = $EditionCaption; Mode = 'AppOnly'
            Supported = $false; RequiresAdmin = $false; ExeName = $exeName
            StudentUser = $StudentUser; Allowlist = $Allowlist
            Reason = 'Home edition has no Shell Launcher/Assigned Access kiosk support.'
            Steps = @(
                'Install the student app normally; make no kiosk OS changes.',
                'Log the incompatibility for the administrator.'
            )
            Warnings = @('Windows Home cannot be kiosked; app-only supervised use only.')
        }
    }

    return [PSCustomObject]@{
        Edition = $edition; EditionCaption = $EditionCaption; Mode = 'AppOnly'
        Supported = $false; RequiresAdmin = $false; ExeName = $exeName
        StudentUser = $StudentUser; Allowlist = $Allowlist
        Reason = 'Unknown Windows edition: safe app-only mode (no OS changes).'
        Steps = @('Install the student app normally; make no kiosk OS changes.')
        Warnings = @('Edition could not be identified; refusing to force kiosk settings.')
    }
}

function New-KAREULMAppLockerPolicy {
    [CmdletBinding(SupportsShouldProcess = $true)]
    param(
        [Parameter(Mandatory = $true)][string[]]$Allowlist,
        [Parameter(Mandatory = $true)][string]$OutputPath
    )
    $rules = @()
    foreach ($path in $Allowlist) {
        if ([string]::IsNullOrWhiteSpace($path)) { continue }
        $escaped = [System.Security.SecurityElement]::Escape($path)
        $id = '{' + [guid]::NewGuid().ToString() + '}'
        $rules += "      <FilePathRule Id=`"$id`" Name=`"Allowed app`" Description=`"KARE ULM approved practical application`" UserOrGroupSid=`"S-1-1-0`" Action=`"Allow`"><Conditions><FilePathCondition Path=`"$escaped`"/></Conditions></FilePathRule>"
    }
    if ($rules.Count -eq 0) { throw 'Allowlist is empty; nothing to generate.' }
    $xml = @"
<AppLockerPolicy Version="1">
  <RuleCollection Type="Exe" EnforcementMode="Enabled">
$($rules -join "`n")
  </RuleCollection>
</AppLockerPolicy>
"@
    if ($PSCmdlet.ShouldProcess($OutputPath, 'Write AppLocker policy XML')) {
        $parent = Split-Path $OutputPath -Parent
        if ($parent -and -not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
        Set-Content -Path $OutputPath -Value $xml -Encoding UTF8
    }
    return $OutputPath
}

function Set-KAREULMShellLauncher {
    [CmdletBinding(SupportsShouldProcess = $true)]
    param(
        [Parameter(Mandatory = $true)][string]$ExePath,
        [switch]$ConfirmGlobalShell
    )
    if (-not $ConfirmGlobalShell) {
        throw 'SetCustomShell is global until per-user lists are configured. Re-run with -ConfirmGlobalShell only on a tested VM image, after reading README.md.'
    }
    $fullExe = (Resolve-Path $ExePath).Path
    $namespace = 'root\standardcimv2\embedded'
    $launcher = Get-CimInstance -Namespace $namespace -ClassName 'CIM_ShellLauncher' -ErrorAction Stop |
        Select-Object -First 1
    if (-not $launcher) {
        throw 'CIM_ShellLauncher instance not found. Enable the Embedded Shell Launcher feature first (DISM /Online /Enable-Feature /FeatureName:Client-EmbeddedShellLauncher).'
    }
    if ($PSCmdlet.ShouldProcess($fullExe, 'SetCustomShell (Shell Launcher)')) {
        $null = $launcher | Invoke-CimMethod -MethodName 'SetCustomShell' -Arguments @{ Shell = $fullExe; Action = 0 } -ErrorAction Stop
        $check = $launcher | Invoke-CimMethod -MethodName 'GetCustomShell' -ErrorAction Stop
        if ($check.Shell -ne $fullExe) {
            try {
                $null = $launcher | Invoke-CimMethod -MethodName 'SetCustomShell' -Arguments @{ Shell = 'C:\Windows\explorer.exe'; Action = 0 } -ErrorAction Stop
            } catch { }
            throw "Shell Launcher verification failed (read back '$($check.Shell)'); rolled back to explorer.exe where possible."
        }
    }
}

function Install-KAREULMKiosk {
    [CmdletBinding(SupportsShouldProcess = $true)]
    param(
        [Parameter(Mandatory = $true)][string]$ExePath,
        [string]$StudentUser = 'KAREStudent',
        [System.Security.SecureString]$StudentPassword,
        [string[]]$Allowlist = @(),
        [switch]$ConfigureShellLauncher,
        [switch]$ConfirmGlobalShell,
        [switch]$ApplyAppLocker
    )
    $plan = Get-KAREULMKioskPlan -ExePath $ExePath -StudentUser $StudentUser -Allowlist $Allowlist
    $applied = $false

    if ($plan.Mode -eq 'AppOnly' -and $plan.Edition -eq 'home') {
        Write-Warning 'Windows Home: kiosk not supported. No OS changes made.'
        $plan | Add-Member Applied $false
        return $plan
    }

    if ($PSCmdlet.ShouldProcess($StudentUser, 'Ensure dedicated standard student account')) {
        $applied = $true
        $existing = Get-LocalUser -Name $StudentUser -ErrorAction SilentlyContinue
        if (-not $existing) {
            if (-not $StudentPassword) {
                throw "Student account '$StudentUser' does not exist. Re-run with -StudentPassword (SecureString) to create it."
            }
            New-LocalUser -Name $StudentUser -Password $StudentPassword -FullName 'KARE ULM Student' -Description 'KARE ULM student kiosk account' -AccountNeverExpires | Out-Null
        }
        $groups = (Get-LocalUser -Name $StudentUser).PrincipalSource
        if ($groups -ne 'Local') { Write-Warning "User $StudentUser principal source is $groups; verify it is a standard local account." }
        try { Add-LocalGroupMember -Group 'Users' -Member $StudentUser -ErrorAction Stop } catch { }
    }

    if ($plan.Mode -eq 'ShellLauncher' -and $ConfigureShellLauncher) {
        Set-KAREULMShellLauncher -ExePath $ExePath -ConfirmGlobalShell:$ConfirmGlobalShell
        $applied = $true
    } else {
        # Safe supervised fallback: Startup shortcut in the student profile.
        $startupDir = Join-Path $env:SystemDrive "Users\$StudentUser\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup"
        $linkPath = Join-Path $startupDir 'KARE ULM Student.lnk'
        if ($PSCmdlet.ShouldProcess($linkPath, 'Create supervised startup shortcut')) {
            $applied = $true
            if (-not (Test-Path $startupDir)) { New-Item -ItemType Directory -Path $startupDir -Force | Out-Null }
            $shell = New-Object -ComObject WScript.Shell
            $shortcut = $shell.CreateShortcut($linkPath)
            $shortcut.TargetPath = (Resolve-Path $ExePath).Path
            $shortcut.Arguments = '--kiosk'
            $shortcut.WorkingDirectory = Split-Path (Resolve-Path $ExePath).Path
            $shortcut.Save()
        }
    }

    if ($ApplyAppLocker -and $Allowlist.Count -gt 0) {
        $policyPath = Join-Path $env:TEMP 'kare-ulm-applocker.xml'
        New-KAREULMAppLockerPolicy -Allowlist $Allowlist -OutputPath $policyPath
        if ($PSCmdlet.ShouldProcess($policyPath, 'Apply AppLocker allowlist policy')) {
            $applied = $true
            $backupPath = Join-Path $env:TEMP 'kare-ulm-applocker-backup.xml'
            try {
                Get-AppLockerPolicy -Effective -ErrorAction Stop | Export-AppLockerPolicy -Path $backupPath -ErrorAction Stop
                Write-Host "Previous AppLocker policy backed up to $backupPath"
            } catch { Write-Warning 'Could not back up the current AppLocker policy; continuing without a backup.' }
            Set-AppLockerPolicy -XmlPolicy (Get-Content $policyPath -Raw) -Replace
        }
    }

    $plan | Add-Member Applied $applied
    return $plan
}

function Remove-KAREULMKiosk {
    [CmdletBinding(SupportsShouldProcess = $true)]
    param(
        [string]$StudentUser = 'KAREStudent',
        [string]$RestoreAppLockerBackup,
        [switch]$RemoveStudentUser
    )
    if ($PSCmdlet.ShouldProcess($StudentUser, 'Remove KARE ULM kiosk configuration')) {
        $startupDir = Join-Path $env:SystemDrive "Users\$StudentUser\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup"
        $linkPath = Join-Path $startupDir 'KARE ULM Student.lnk'
        if (Test-Path $linkPath) { Remove-Item $linkPath -Force }
        try {
            $launcher = Get-CimInstance -Namespace 'root\standardcimv2\embedded' -ClassName 'CIM_ShellLauncher' -ErrorAction Stop |
                Select-Object -First 1
            if ($launcher) {
                $null = $launcher | Invoke-CimMethod -MethodName 'SetCustomShell' -Arguments @{ Shell = 'C:\Windows\explorer.exe'; Action = 0 } -ErrorAction Stop
                Write-Host 'Shell Launcher custom shell reset to explorer.exe.'
            }
        } catch { Write-Warning "Shell Launcher rollback skipped: $($_.Exception.Message)" }
        if ($RestoreAppLockerBackup -and (Test-Path $RestoreAppLockerBackup)) {
            Set-AppLockerPolicy -XmlPolicy (Get-Content $RestoreAppLockerBackup -Raw) -Replace
            Write-Host "AppLocker policy restored from $RestoreAppLockerBackup"
        }
        if ($RemoveStudentUser) {
            Remove-LocalUser -Name $StudentUser -ErrorAction SilentlyContinue
        }
    }
}

Export-ModuleMember -Function @(
    'ConvertTo-KAREULMEditionKey',
    'Get-KAREULMEditionCaption',
    'Test-KAREULMShellLauncherAvailable',
    'Get-KAREULMKioskPlan',
    'New-KAREULMAppLockerPolicy',
    'Set-KAREULMShellLauncher',
    'Install-KAREULMKiosk',
    'Remove-KAREULMKiosk'
)
