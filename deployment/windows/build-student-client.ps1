$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$StudentDir = Join-Path $RepoRoot "student-client"
$SrcDir = Join-Path $StudentDir "src"
$VenvDir = Join-Path $StudentDir ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"
$BuildDir = Join-Path $StudentDir "build"
$DistDir = Join-Path $StudentDir "dist"
$LogoPath = Join-Path $SrcDir "student_client\ui\assets\kare-logo.png"
$IconPath = Join-Path $BuildDir "kare-logo.ico"
$Main = Join-Path $SrcDir "student_client\__main__.py"
$ExeName = "KARE ULM Student Client"

Write-Host "Building $ExeName from $RepoRoot"

if (-not (Test-Path $Python)) {
    Write-Host "Creating virtual environment..."
    python -m venv $VenvDir
}

& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $StudentDir "requirements.txt") pyinstaller Pillow

if (-not (Test-Path $BuildDir)) {
    New-Item -ItemType Directory -Path $BuildDir | Out-Null
}

$IconScriptPath = Join-Path $BuildDir "make_student_icon.py"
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
if ($LASTEXITCODE -ne 0) { throw "Student icon generation failed" }

# PyInstaller logs to stderr; do not let PowerShell's Stop preference turn
# its INFO output into a terminating NativeCommandError. Check the real
# exit code instead.
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "$ExeName" `
    --distpath "$DistDir" `
    --icon "$IconPath" `
    --add-data "$LogoPath;student_client/ui/assets" `
    --exclude-module PySide6.QtWebEngine `
    --exclude-module PySide6.QtWebEngineCore `
    --exclude-module PySide6.QtPdf `
    --exclude-module PySide6.QtQml `
    --exclude-module PySide6.QtQuick `
    --paths "$SrcDir" `
    "$Main"
$PyInstallerExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP
if ($PyInstallerExit -ne 0) { throw "PyInstaller failed with exit code $PyInstallerExit" }

Write-Host "Built standalone app: $DistDir\$ExeName.exe"

$Iss = Join-Path $PSScriptRoot "installer\kare-ulm-student.iss"
if (Test-Path $Iss) {
    $Inno = Get-Command iscc.exe -ErrorAction SilentlyContinue
    if ($Inno) {
        $PrevEAP = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & $Inno.Source $Iss
        $InnoExit = $LASTEXITCODE
        $ErrorActionPreference = $PrevEAP
        if ($InnoExit -ne 0) { throw "Inno Setup student installer failed with exit code $InnoExit" }
        Write-Host "Installer created in deployment\windows\output"
    } else {
        Write-Host "Inno Setup iscc.exe not found. Build kare-ulm-student.iss with Inno Setup when available."
    }
}
