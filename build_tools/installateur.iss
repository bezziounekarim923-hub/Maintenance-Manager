; ==========================================================================
;  Maintenance Manager - script d'installation Inno Setup 6
;  Genere dist\Setup_MaintenanceManager.exe
; ==========================================================================
#define MonApp "Maintenance Manager"
#define MaVersion "1.0.0"
#define MonEditeur "Maintenance Manager"
#define MonExe "MaintenanceManager.exe"

[Setup]
AppName={#MonApp}
AppVersion={#MaVersion}
AppPublisher={#MonEditeur}
DefaultDirName={autopf}\MaintenanceManager
DefaultGroupName={#MonApp}
OutputDir=..\dist
OutputBaseFilename=Setup_MaintenanceManager
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "raccourcibureau"; Description: "Creer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"

[Files]
Source: "..\dist\MaintenanceManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs

[Dirs]
Name: "{userappdata}\MaintenanceManager"

[Icons]
Name: "{group}\{#MonApp}"; Filename: "{app}\{#MonExe}"
Name: "{group}\Documentation"; Filename: "{app}\docs\GUIDE_UTILISATEUR.md"
Name: "{group}\Desinstaller {#MonApp}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MonApp}"; Filename: "{app}\{#MonExe}"; Tasks: raccourcibureau

[Registry]
; Les donnees (base SQLite, manuels, photos) sont stockees dans le profil utilisateur
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "MM_DATA_DIR"; \
    ValueData: "{userappdata}\MaintenanceManager"; Flags: preservestringtype

[Run]
Filename: "{app}\{#MonExe}"; Description: "Lancer {#MonApp}"; Flags: nowait postinstall skipifsilent
