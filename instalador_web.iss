; Script do Inno Setup 7 - Web Installer (Stub Installer estilo Chrome)
#define MyAppName "MolPAS"
#define MyAppVersion "v0.0.3"
#define MyAppPublisher "Rodrigo Santos"
#define MyAppExeName "MolPAS.exe"

; Link direto de download no GitHub Releases
#define PayloadURL "https://github.com/Rodrigo2488/MolPAS-Dependencies/releases/download/v0.0.3-dependencies/MolPAS_Payload.zip"

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\icone.ico
DefaultDirName={autopf}\{#MyAppName}
UsePreviousAppDir=yes
CloseApplications=yes
DefaultGroupName={#MyAppName}
OutputDir=.\
OutputBaseFilename=MolPAS_Setup_v0.0.3
Compression=lzma2/ultra64
SolidCompression=yes
SetupIconFile=icone.ico
LicenseFile=LICENSE
ArchitecturesInstallIn64BitMode=x64compatible
DisableWelcomePage=no
WizardStyle=modern
ArchiveExtraction=full

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "icone.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_LICENSES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{tmp}\MolPAS_Payload.zip"; DestDir: "{app}"; Flags: external extractarchive recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icone.ico"
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icone.ico"

[Run]
Description: "Launch MolPAS"; Filename: "{app}\{#MyAppExeName}"; Flags: nowait postinstall skipifsilent runasoriginaluser
Filename: "{app}\{#MyAppExeName}"; Flags: nowait skipifnotsilent runasoriginaluser

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\*.*"

[Code]
var
  DownloadPage: TDownloadWizardPage;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if ProgressMax > 0 then
    DownloadPage.Msg2Label.Caption := Format('Downloaded: %.1f MB of %.1f MB (%.0f%%)', [Progress / 1048576.0, ProgressMax / 1048576.0, (Progress * 100.0) / ProgressMax])
  else
    DownloadPage.Msg2Label.Caption := Format('Downloaded: %.1f MB', [Progress / 1048576.0]);
  Result := True;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), 'Downloading MolPAS application files and dependencies...', @OnDownloadProgress);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  ZipPath: String;
  CustomPayload: String;
begin
  Result := True;
  if CurPageID = wpReady then begin
    ZipPath := ExpandConstant('{tmp}\MolPAS_Payload.zip');
    CustomPayload := ExpandConstant('{param:PAYLOAD|}');
    if (CustomPayload <> '') and FileExists(CustomPayload) then begin
      if not RenameFile(CustomPayload, ZipPath) then
        FileCopy(CustomPayload, ZipPath, False);
      Result := True;
      Exit;
    end;

    DownloadPage.Clear;
    DownloadPage.Add('{#PayloadURL}', 'MolPAS_Payload.zip', '');
    if WizardSilent then
      WizardForm.Show;
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
        Result := True;
      except
        if DownloadPage.AbortedByUser then
          Log('Download cancelled by user.')
        else
          SuppressibleMsgBox('Failed to download MolPAS files: ' + GetExceptionMessage + #13#10 + 'Please check your internet connection and try again.', mbError, MB_OK, IDOK);
        Result := False;
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ZipPath: String;
begin
  if CurStep = ssPostInstall then begin
    ZipPath := ExpandConstant('{tmp}\MolPAS_Payload.zip');
    if FileExists(ZipPath) then
      DeleteFile(ZipPath);
  end;
end;
