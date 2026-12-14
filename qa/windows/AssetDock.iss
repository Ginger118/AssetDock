[Setup]
#ifdef Smoke
AppId=AssetDock.Test.LocalOnly
CreateUninstallRegKey=no
#else
AppId=AssetDock.Windows.Local
Uninstallable=not PortableMode
#endif
AppName=AssetDock
AppVersion={#Version}
VersionInfoVersion={#Version}.0
DefaultDirName={localappdata}\Programs\AssetDock
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\AssetDock.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=no
UsePreviousAppDir=no
OutputBaseFilename=AssetDock-Setup

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Icons]
#ifdef Smoke
Name: "{app}\SmokeShortcut"; Filename: "{app}\AssetDock.exe"; Tasks: desktopicon
#else
Name: "{userprograms}\AssetDock"; Filename: "{app}\AssetDock.exe"; Check: not PortableMode
Name: "{userdesktop}\AssetDock"; Filename: "{app}\AssetDock.exe"; Tasks: desktopicon; Check: not PortableMode
#endif

[Run]
Filename: "{app}\AssetDock.exe"; Description: "Open AssetDock"; Flags: postinstall nowait skipifsilent

[Code]
function PortableMode: Boolean;
begin
  Result := ExpandConstant('{param:PORTABLE|0}') = '1';
end;
