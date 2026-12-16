#ifndef MyBuildId
#define MyBuildId ""
#endif
#define AppName "KARE ULM Faculty Server"
#define AppVersion "0.1.0"
#define AppExe "KARE ULM Faculty Server.exe"
#define FirewallRule "KARE ULM Faculty Server (TCP 8000)"

[Setup]
AppId={{2C9B7F51-6A4D-4E88-B1D3-9F0A5C7E2D64}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
DefaultDirName={autopf}\KARE ULM Faculty Server
DefaultGroupName=KARE ULM
PrivilegesRequired=admin
OutputDir=..\output
OutputBaseFilename=KARE-ULM-Faculty-Server-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AllowNoIcons=yes
UninstallDisplayIcon={app}\{#AppExe}
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"
Name: "startatlogin"; Description: "Start automatically when this PC turns on (recommended)"; GroupDescription: "Startup:"

[Files]
Source: "..\output\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\faculty\faculty-server.env.example"; DestDir: "{app}"; DestName: "faculty-server.env.example"; Flags: ignoreversion
Source: "..\faculty\Install-KARE-ULM-Autostart.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\faculty\Setup-Admin.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\faculty\Remove-KARE-ULM-Autostart.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\faculty\Start-KARE-ULM.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\faculty\README.md"; DestDir: "{app}"; DestName: "README.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Parameters: "--build-id {#MyBuildId}"
Name: "{group}\Setup administrator (Srinath V V)"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\Setup-Admin.ps1"" -ExePath ""{app}\{#AppExe}"""
Name: "{group}\{#AppName} (no browser)"; Filename: "{app}\{#AppExe}"; Parameters: "--no-browser --build-id {#MyBuildId}"
Name: "{group}\Read me"; Filename: "{app}\README.txt"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Parameters: "--build-id {#MyBuildId}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Parameters: "--no-browser --build-id {#MyBuildId}"; Tasks: startatlogin

[Run]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""{#FirewallRule}"" dir=in action=allow protocol=TCP localport=8000"; Flags: runhidden; StatusMsg: "Allowing lab LAN access on TCP port 8000..."
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\Install-KARE-ULM-Autostart.ps1"" -ExePath ""{app}\{#AppExe}"""; Flags: runhidden waituntilterminated; Tasks: startatlogin; StatusMsg: "Registering automatic start when this PC turns on..."

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""{#FirewallRule}"""; Flags: runhidden
