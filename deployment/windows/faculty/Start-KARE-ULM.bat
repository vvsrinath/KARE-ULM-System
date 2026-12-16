@echo off
rem KARE ULM - double-click to start the faculty server and open the dashboard.
rem No npm / pip commands are needed: the packaged .exe does everything.
setlocal
cd /d "%~dp0"

set "EXE="
if exist "%~dp0..\..\output\KARE ULM Faculty Server.exe" set "EXE=%~dp0..\..\output\KARE ULM Faculty Server.exe"
if not defined EXE if exist "%LOCALAPPDATA%\Programs\KARE ULM Faculty Server\KARE ULM Faculty Server.exe" set "EXE=%LOCALAPPDATA%\Programs\KARE ULM Faculty Server\KARE ULM Faculty Server.exe"
if not defined EXE if exist "C:\Program Files\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe" set "EXE=C:\Program Files\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe"
if not defined EXE if exist "C:\Program Files (x86)\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe" set "EXE=C:\Program Files (x86)\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe"

if not defined EXE (
  echo KARE ULM Faculty Server.exe was not found.
  echo Please run the faculty installer first, or build it with deployment\windows\build-faculty-server.ps1
  pause
  exit /b 1
)

echo Starting KARE ULM Faculty Server...
start "KARE ULM Faculty Server" "%EXE%"
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8000/"
exit /b 0
