; KARE ULM System - single Windows installer template (Inno Setup)
; Build on Windows IT machine. Bundles app files; install Node/Mongo prerequisites first or bundle offline installers.

#define MyAppName "KARE ULM System"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Kalasalingam University"

[Setup]
AppId={{C7F0A6F2-6D7B-4D4A-9D62-KAREULM}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\KARE ULM System
DefaultGroupName=KARE ULM System
OutputBaseFilename=KARE-ULM-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "server"; Description: "Install Lab Server (API)"; GroupDescription: "Components:"
Name: "labconsole"; Description: "Install Faculty/Admin Lab Console"; GroupDescription: "Components:"
Name: "student"; Description: "Install Student Kiosk"; GroupDescription: "Components:"

[Files]
; Build outputs should be placed here before compiling installer.
Source: "..\..\apps\api\dist\*"; DestDir: "{app}\server\dist"; Flags: ignoreversion recursesubdirs createallsubdirs; Tasks: server
Source: "..\..\apps\api\package.json"; DestDir: "{app}\server"; Flags: ignoreversion; Tasks: server
Source: "..\..\.env.example"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "..\..\apps\lab-console\dist\*"; DestDir: "{app}\lab-console"; Flags: ignoreversion recursesubdirs createallsubdirs; Tasks: labconsole
Source: "..\..\apps\student-kiosk\dist\*"; DestDir: "{app}\student-kiosk"; Flags: ignoreversion recursesubdirs createallsubdirs; Tasks: student

[Icons]
Name: "{group}\KARE ULM Lab Console"; Filename: "{app}\lab-console\index.html"; Tasks: labconsole
Name: "{group}\KARE ULM Student Kiosk"; Filename: "{app}\student-kiosk\index.html"; Tasks: student

[Run]
Filename: "powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\Setup-LabServer.ps1"""; Flags: runhidden; Tasks: server; StatusMsg: "Configuring lab server..."

[Code]
// Prerequisites (install separately/offline): Node.js LTS, MongoDB Community, WebView2 runtime.
// For true single-install, bundle prerequisite installers and run silently with IT approval.
