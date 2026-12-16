param(
    [string]$BuildId = "",
    [string]$SemesterStart = ""
)
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$BackendDir = Join-Path $RepoRoot "backend"
$DashboardDir = Join-Path $RepoRoot "faculty-dashboard"
$FacultyDir = Join-Path $PSScriptRoot "faculty"
$OutputDir = Join-Path $PSScriptRoot "output"
$WorkDir = Join-Path $FacultyDir "build"
$VenvDir = Join-Path $FacultyDir ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"
$Launcher = Join-Path $FacultyDir "server_launcher.py"
$EnvTemplate = Join-Path $FacultyDir "faculty-server.env.example"
$Bootstrap = Join-Path $BackendDir "bootstrap_admin.py"
$ExeName = "KARE ULM Faculty Server"
$Iss = Join-Path $PSScriptRoot "installer\kare-ulm-faculty.iss"

Write-Host "Building $ExeName from $RepoRoot"

if (-not (Test-Path $Bootstrap)) {
    throw "backend\bootstrap_admin.py is missing. Update the backend before building the faculty installer."
}

if (-not (Test-Path $Python)) {
    Write-Host "Creating virtual environment..."
    python -m venv $VenvDir
}

& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $BackendDir "requirements.txt") pyinstaller Pillow

Write-Host "Building faculty dashboard..."
Push-Location $DashboardDir
try {
    if (Test-Path (Join-Path $DashboardDir "package-lock.json")) {
        npm ci
    } else {
        npm install
    }
    npm run build
} finally {
    Pop-Location
}

$DashboardDist = Join-Path $DashboardDir "dist"
if (-not (Test-Path (Join-Path $DashboardDist "index.html"))) {
    throw "Dashboard build did not produce dist\index.html"
}

if (-not (Test-Path $WorkDir)) {
    New-Item -ItemType Directory -Path $WorkDir | Out-Null
}
if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$LogoPath = Join-Path $DashboardDir "public\kare-logo.png"
if (-not (Test-Path $LogoPath)) {
    $LogoPath = Join-Path $RepoRoot "student-client\src\student_client\ui\assets\kare-logo.png"
}
$IconPath = Join-Path $WorkDir "kare-logo.ico"
if (Test-Path $LogoPath) {
    $IconScriptPath = Join-Path $WorkDir "make_faculty_icon.py"
    @'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGBA")
size = max(im.size)
canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
canvas.save(sys.argv[2], format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
'@ | Set-Content -Path $IconScriptPath -Encoding UTF8
    & $Python $IconScriptPath $LogoPath $IconPath
    if ($LASTEXITCODE -ne 0) { throw "Faculty icon generation failed" }
}

# Stage the env template with this semester build's identity stamped in.
# Example: .\build-faculty-server.ps1 -BuildId "2027-S1" -SemesterStart "2027-01-05"
$StagedEnvTemplate = Join-Path $WorkDir "faculty-server.env.example"
Copy-Item $EnvTemplate $StagedEnvTemplate -Force
if ($BuildId) {
    Add-Content $StagedEnvTemplate "`nPRODUCT_BUILD_ID=$BuildId"
}
if ($SemesterStart) {
    Add-Content $StagedEnvTemplate "`nSEMESTER_START_AT=$SemesterStart"
}

$PyInstallerArgs = @(
    "--noconfirm",
    "--clean",
    "--onefile",
    "--console",
    "--name", $ExeName,
    "--distpath", $OutputDir,
    "--workpath", $WorkDir,
    "--specpath", $WorkDir,
    "--paths", $BackendDir,
    "--add-data", "$DashboardDist;kare_ulm_dashboard",
    "--add-data", "$StagedEnvTemplate;.",
    "--add-data", "$Bootstrap;.",
    "--add-data", "$(Join-Path $BackendDir 'alembic.ini');.",
    "--add-data", "$(Join-Path $BackendDir 'migrations');migrations",
    "--hidden-import", "app.main",
    "--hidden-import", "app.core.config",
    "--hidden-import", "bootstrap_admin",
    "--hidden-import", "uvicorn.logging",
    "--hidden-import", "uvicorn.loops.auto",
    "--hidden-import", "uvicorn.protocols.http.auto",
    "--hidden-import", "uvicorn.protocols.websockets.auto",
    "--hidden-import", "sqlalchemy.dialects.sqlite",
    "--hidden-import", "alembic",
    "--hidden-import", "openpyxl",
    "--hidden-import", "reportlab",
    $Launcher
)
if (Test-Path $IconPath) {
    $PyInstallerArgs = @("--icon", $IconPath) + $PyInstallerArgs
}

# PyInstaller logs to stderr; see build-student-client.ps1 for why the
# Stop preference is relaxed around this call and the exit code checked.
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $Python -m PyInstaller @PyInstallerArgs
$PyInstallerExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP
if ($PyInstallerExit -ne 0) { throw "PyInstaller failed with exit code $PyInstallerExit" }

Write-Host "Built standalone faculty server: $OutputDir\$ExeName.exe"

if (Test-Path $Iss) {
    $Inno = Get-Command iscc.exe -ErrorAction SilentlyContinue
    if ($Inno) {
        $PrevEAP = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        if ($BuildId) {
            & $Inno.Source "/DMyBuildId=$BuildId" $Iss
        } else {
            & $Inno.Source $Iss
        }
        $InnoExit = $LASTEXITCODE
        $ErrorActionPreference = $PrevEAP
        if ($InnoExit -ne 0) { throw "Inno Setup faculty installer failed with exit code $InnoExit" }
        Write-Host "Faculty installer created in deployment\windows\output"
    } else {
        Write-Host "Inno Setup iscc.exe not found. Build kare-ulm-faculty.iss with Inno Setup when available."
    }
}
