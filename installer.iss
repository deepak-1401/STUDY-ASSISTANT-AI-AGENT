[Setup]
AppName=Study Assistant AI Agent
AppVersion=1.0.1
DefaultDirName={autopf}\StudyAssistantAI
DefaultGroupName=Study Assistant AI Agent
OutputDir=release
OutputBaseFilename=StudyAssistantAI-Setup-v1.0
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
Source: "dist\StudyAssistantAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Study Assistant AI Agent"; Filename: "{app}\StudyAssistantAI.exe"
Name: "{autodesktop}\Study Assistant AI Agent"; Filename: "{app}\StudyAssistantAI.exe"

[Run]
; 1. Install Ollama ONLY if it is not already installed on this PC
Filename: "winget"; \
  Parameters: "install --id Ollama.Ollama -e --silent --accept-source-agreements --accept-package-agreements"; \
  StatusMsg: "Ollama not detected. Installing local AI engine (Ollama)..."; \
  Flags: runhidden waituntilterminated skipifdoesntexist; \
  Check: IsOllamaMissing

; 2. Start Ollama if needed, check if qwen3.5:2b exists, and pull it ONLY if missing
Filename: "powershell.exe"; \
  Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""$env:Path += ';' + $env:LOCALAPPDATA + '\Programs\Ollama'; if (-not (Get-Process ollama -ErrorAction SilentlyContinue)) {{ Start-Process ollama -ArgumentList 'serve' -WindowStyle Hidden; Start-Sleep -Seconds 3 }}; if (-not ((ollama list 2>$null) -match 'qwen3\.5:2b')) {{ ollama pull qwen3.5:2b }}"""; \
  StatusMsg: "Verifying local AI model (qwen3.5:2b)... This may take a few minutes on first setup."; \
  Flags: runhidden waituntilterminated

; 3. Launch the Study Assistant desktop app once setup finishes
Filename: "{app}\StudyAssistantAI.exe"; \
  Description: "Launch Study Assistant AI Agent"; \
  Flags: nowait postinstall skipifsilent

[Code]
function IsOllamaMissing: Boolean;
var
  DefaultPath: String;
  ResultCode: Integer;
begin
  DefaultPath := ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe');
  if FileExists(DefaultPath) then
  begin
    Result := False;
    Exit;
  end;

  if Exec('where.exe', 'ollama.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) then
  begin
    Result := False;
    Exit;
  end;

  Result := True;
end;
