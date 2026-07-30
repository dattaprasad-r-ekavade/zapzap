; Inno Setup script for the ZapZap Windows installer.
;
; ZapZap is bundled by PyInstaller in one-folder (onedir) mode, so the
; QtWebEngine payload is installed once instead of being unpacked into a
; temporary directory on every launch. This installer turns that folder back
; into the single .exe download users expect.
;
; Required defines (passed by build.ps1 with /D):
;   MyAppVersion         application version, e.g. 7.1
;   MySourceDir          PyInstaller onedir output, e.g. C:\...\dist\ZapZap
;   MyOutputDir          where the installer is written, e.g. C:\...\dist
;   MyOutputBaseFilename installer name without extension
;   MyIconFile           multi-resolution .ico produced by make_icon.py
;   MyLicenseFile        path to the repository LICENSE

#ifndef MyAppVersion
  #error MyAppVersion must be defined
#endif
#ifndef MySourceDir
  #error MySourceDir must be defined
#endif
#ifndef MyOutputDir
  #error MyOutputDir must be defined
#endif
#ifndef MyOutputBaseFilename
  #error MyOutputBaseFilename must be defined
#endif
#ifndef MyIconFile
  #error MyIconFile must be defined
#endif
#ifndef MyLicenseFile
  #error MyLicenseFile must be defined
#endif

#define MyAppName "ZapZap"
#define MyAppPublisher "Rafael Tosta"
#define MyAppURL "https://rtosta.com/zapzap/"
#define MyAppExeName "ZapZap.exe"

[Setup]
; Keep this GUID stable forever: Windows uses it to recognise upgrades.
AppId={{8F3C6A2E-7B41-4C9D-9E52-1A6D0B7F3C84}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL=https://github.com/rafatosta/zapzap/issues
AppUpdatesURL=https://github.com/rafatosta/zapzap/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}

; Install per user so no UAC prompt is shown and no admin account is needed.
; With lowest privileges {autopf} resolves to {localappdata}\Programs.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
AllowNoIcons=yes

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

SourceDir={#MySourceDir}
OutputDir={#MyOutputDir}
OutputBaseFilename={#MyOutputBaseFilename}
SetupIconFile={#MyIconFile}
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}

; The payload is mostly already-compressed Qt DLLs; lzma2/max with solid
; compression keeps the download close to the old onefile size.
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
LicenseFile={#MyLicenseFile}

; Replacing Qt DLLs fails while ZapZap is running, so ask to close it first.
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Recurse the whole onedir tree: ZapZap.exe plus the _internal payload.
Source: "*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
; AutostartManager writes this value from inside the app. Leave it alone on
; install so an upgrade keeps the user's choice, and drop it on uninstall so
; Windows does not keep launching a removed executable at login.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "ZapZap"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; QtWebEngine writes generated caches next to the payload it was started from.
Type: filesandordirs; Name: "{app}\_internal"
