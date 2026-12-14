# Build KARE ULM installers on a local Windows IT machine (offline-friendly after prerequisites are installed).
# Prerequisites: Node.js LTS, Rust toolchain, Visual Studio Build Tools, WebView2.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

Write-Host "Building Student Kiosk..."
Set-Location "$root\apps\student-kiosk"
npm install
npm run tauri build

Write-Host "Building Lab Console..."
Set-Location "$root\apps\lab-console"
npm install
npm run tauri build

Write-Host "Build outputs:"
Write-Host "  apps/student-kiosk/src-tauri/target/release/bundle/"
Write-Host "  apps/lab-console/src-tauri/target/release/bundle/"
