#ifndef MyAppVersion
  #define MyAppVersion "2.0.0"
#endif
[Setup]
AppName=FeatherWin
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\FeatherWin
DefaultGroupName=FeatherWin
OutputBaseFilename=FeatherWin-Setup
OutputDir=..\dist
SetupIconFile=..\assets\icon.ico
PrivilegesRequired=admin
Compression=lzma2
WizardStyle=modern
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
[Files]
Source: "..\dist\FeatherWin.exe"; DestDir: "{app}"
[Icons]
Name: "{group}\FeatherWin"; Filename: "{app}\FeatherWin.exe"
Name: "{commondesktop}\FeatherWin"; Filename: "{app}\FeatherWin.exe"
[Run]
Filename: "{app}\FeatherWin.exe"; Flags: postinstall nowait skipifsilent
