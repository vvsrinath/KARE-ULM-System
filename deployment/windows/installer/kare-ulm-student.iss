#define AppName "KARE ULM Student Client"
#define AppVersion "0.1.0"
#define AppExe "KARE ULM Student Client.exe"

[Setup]
AppId={{8F5A1C4E-3D27-4B6A-9E11-7C2B4A6D8F03}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
DefaultDirName={localappdata}\KARE ULM\Student Client
DefaultGroupName=KARE ULM
PrivilegesRequired=lowest
OutputDir=..\output
OutputBaseFilename=KARE-ULM-Student-Client-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AllowNoIcons=yes
UninstallDisplayIcon={app}\{#AppExe}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"
Name: "kiosk"; Description: "Configure student kiosk (Education/Enterprise Shell Launcher opt-in; safe supervised mode elsewhere)"; GroupDescription: "Student kiosk:"; Flags: unchecked

[Files]
Source: "..\..\..\student-client\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\kiosk\KARE-ULM-Kiosk.psm1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\kiosk\Install-KioskFromInstaller.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\kiosk\README.md"; DestDir: "{app}"; DestName: "KIOSK-README.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName} now"; Flags: nowait postinstall skipifsilent
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\Install-KioskFromInstaller.ps1"" -ExePath ""{app}\{#AppExe}"""; Flags: runhidden waituntilterminated; Tasks: kiosk; StatusMsg: "Configuring student kiosk (safe supervised mode; see KIOSK-README.txt)..."
