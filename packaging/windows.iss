; Inno Setup script for UNscan. Build after PyInstaller, from the repository root:
;   iscc /DAppVersion=0.1.0 packaging\windows.iss
; The result is dist\installer\UNscan-Setup.exe. The release workflow also passes
; /DAppNumericVersion (0.2.0 for 0.2.0b1) and /DAppURL (the repository's web address).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef AppNumericVersion
  #define AppNumericVersion "0.0.0"
#endif
#define AppName "UNscan"
#define AppExe "UNscan.exe"

[Setup]
AppId={{6D0B8E52-3A47-4C1E-9F6B-2E8A71C4D035}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=UNscan contributors
#ifdef AppURL
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
#endif
; Name and version in the file properties of the installer.
VersionInfoVersion={#AppNumericVersion}
VersionInfoProductName={#AppName}
VersionInfoProductTextVersion={#AppVersion}
VersionInfoDescription={#AppName} Setup
VersionInfoCompany=UNscan contributors
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=..\src\unscan\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=..\dist\installer
OutputBaseFilename=UNscan-Setup
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "czech"; MessagesFile: "compiler:Languages\Czech.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

; An update copies over the old files and removes none. The old version's .dist-info folder
; would stay beside the new one, and the app would go on reading the old version number.
; Settings and models are in {localappdata}\{#AppName}, not here.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source:"..\dist\UNscan\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
