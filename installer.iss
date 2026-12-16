[Setup]
AppName=Study Assistant AI Agent
AppVersion=1.0.0
DefaultDirName={autopf}\StudyAssistantAI
DefaultGroupName=Study Assistant AI Agent
OutputDir=release
OutputBaseFilename=StudyAssistantAI-Setup-v1.0
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\StudyAssistantAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Study Assistant AI Agent"; Filename: "{app}\StudyAssistantAI.exe"
Name: "{autodesktop}\Study Assistant AI Agent"; Filename: "{app}\StudyAssistantAI.exe"

[Run]
Filename: "{app}\StudyAssistantAI.exe"; Description: "Launch Study Assistant AI Agent"; Flags: nowait postinstall skipifsilent
