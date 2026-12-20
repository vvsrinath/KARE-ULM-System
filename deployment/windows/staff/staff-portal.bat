@echo off
setlocal EnableExtensions
title KARE ULM Staff Portal

set "CFG_DIR=%LOCALAPPDATA%\KARE_ULM_Staff"
set "CFG_FILE=%CFG_DIR%\server_url.txt"
set "DEFAULT_SERVER_HOST="
if not defined KARE_ULM_STAFF_HEALTH_RETRIES set "KARE_ULM_STAFF_HEALTH_RETRIES=6"

if not exist "%CFG_DIR%" mkdir "%CFG_DIR%"

:main
if exist "%CFG_FILE%" goto readconfig

if defined DEFAULT_SERVER_HOST if not "%DEFAULT_SERVER_HOST%"=="" goto usedefault

echo ==================================================
echo   KARE ULM - Staff ^& Admin Portal Setup
echo ==================================================
echo Enter the Main Faculty PC Name or IP on your lab network.
echo Examples: LAB1-SERVER   or   192.168.1.10   or   http://LAB1-SERVER:8000
:askhost
set "SERVER_HOST="
set /p SERVER_HOST="Server Host: "
set "SERVER_HOST=%SERVER_HOST: =%"
if "%SERVER_HOST%"=="" goto askhost
echo %SERVER_HOST% | findstr /I /B "http://" >nul && goto saveurl
echo %SERVER_HOST% | findstr /I /B "https://" >nul && goto saveurl
echo %SERVER_HOST% | findstr ":" >nul && goto saveport
set "SERVER_URL=http://%SERVER_HOST%:8000"
goto saveurl
:saveport
set "SERVER_URL=http://%SERVER_HOST%"
goto saveurl
:usedefault
set "SERVER_URL=http://%DEFAULT_SERVER_HOST%:8000"
:saveurl
echo %SERVER_URL%>"%CFG_FILE%"
echo Saved. To change the server later, delete %CFG_FILE% and run this again.
echo.

:readconfig
set "SERVER_URL="
set /p SERVER_URL=<"%CFG_FILE%"
set "SERVER_URL=%SERVER_URL: =%"
if "%SERVER_URL%"=="" (
    del "%CFG_FILE%"
    goto main
)

set "TRIES=0"
:checkloop
echo Connecting to %SERVER_URL% ...
curl.exe -fsS -m 4 "%SERVER_URL%/api/v1/health" >nul 2>nul
if not errorlevel 1 goto openportal
set /a TRIES+=1
if %TRIES% GEQ %KARE_ULM_STAFF_HEALTH_RETRIES% goto unreachable
echo Server not reachable yet - the faculty PC may still be starting. Retrying...
timeout /t 2 /nobreak >nul
goto checkloop

:unreachable
echo.
echo Cannot reach the faculty server at %SERVER_URL%
echo Please check: faculty PC is on, the KARE ULM server app is running, and this PC is on the lab network.
if defined KARE_ULM_STAFF_NO_PAUSE goto fail
set /p CHOICE="Press Enter to retry, C to change server, X to exit: "
if /i "%CHOICE%"=="X" goto fail
if /i "%CHOICE%"=="C" goto changeserver
set "TRIES=0"
goto checkloop

:changeserver
del "%CFG_FILE%"
goto main

:openportal
echo Opening KARE ULM Staff Portal...
where msedge.exe >nul 2>nul
if not errorlevel 1 goto openedgepath
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" goto openedgex86
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" goto openedgex64
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" goto openchromex64
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" goto openchromex86
start "" "%SERVER_URL%"
goto doneok

:openedgepath
start "" msedge.exe --app="%SERVER_URL%"
goto doneok
:openedgex86
start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --app="%SERVER_URL%"
goto doneok
:openedgex64
start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --app="%SERVER_URL%"
goto doneok
:openchromex64
start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --app="%SERVER_URL%"
goto doneok
:openchromex86
start "" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" --app="%SERVER_URL%"
goto doneok

:doneok
exit /b 0

:fail
exit /b 2
