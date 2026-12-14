Place built installers here before deploying landing page:
- KARE-ULM-Student-Kiosk.msi (or .exe)
- KARE-ULM-Lab-Console.msi (or .exe)

Build on Windows IT machine:
  powershell -ExecutionPolicy Bypass -File deployment/windows/build-local.ps1
Or trigger GitHub Actions workflow "Build Windows Installers" and download artifacts.
