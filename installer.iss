#define MyAppName "Meraki Lookup"
#define MyAppVersion "1.0.0"
#define MyAppExeName "MerakiLookup.exe"

[Setup]
AppId={{7C7D502D-7D26-4AB1-A821-2B851A5B7E33}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Meraki
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=MerakiLookup-Setup
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64os
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallFilesDir={app}\Uninstall
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "addtopath"; Description: "Add the installation folder to the system PATH"; Flags: unchecked

[Files]
Source: "build\windows\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"

[Code]
const
  EnvironmentKey = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment';
  MerakiHwndBroadcast = $FFFF;
  MerakiWmSettingChange = $001A;
  MerakiSmtoAbortIfHung = $0002;

function SendMessageTimeout(hWnd, Msg, wParam: LongInt; lParam: String;
  fuFlags, uTimeout: LongInt; var lpdwResult: LongInt): LongInt;
  external 'SendMessageTimeoutW@user32.dll stdcall';

procedure BroadcastEnvironmentChange;
var
  MessageResult: LongInt;
begin
  SendMessageTimeout(MerakiHwndBroadcast, MerakiWmSettingChange, 0, 'Environment',
    MerakiSmtoAbortIfHung, 5000, MessageResult);
end;

function PathContainsEntry(const ExistingPath, Entry: string): Boolean;
var
  RemainingPath, CurrentEntry: string;
  SeparatorPosition: Integer;
begin
  RemainingPath := ExistingPath;
  while RemainingPath <> '' do
  begin
    SeparatorPosition := Pos(';', RemainingPath);
    if SeparatorPosition = 0 then
    begin
      CurrentEntry := RemainingPath;
      RemainingPath := '';
    end
    else
    begin
      CurrentEntry := Copy(RemainingPath, 1, SeparatorPosition - 1);
      Delete(RemainingPath, 1, SeparatorPosition);
    end;
    if CompareText(Trim(CurrentEntry), Entry) = 0 then
    begin
      Result := True;
      Exit;
    end;
  end;
  Result := False;
end;

procedure AddInstallDirectoryToSystemPath;
var
  ExistingPath: string;
begin
  if not RegQueryStringValue(HKEY_LOCAL_MACHINE, EnvironmentKey, 'Path', ExistingPath) then
    ExistingPath := '';
  if not PathContainsEntry(ExistingPath, ExpandConstant('{app}')) then
  begin
    if ExistingPath <> '' then
      ExistingPath := ExistingPath + ';';
    ExistingPath := ExistingPath + ExpandConstant('{app}');
    if not RegWriteExpandStringValue(HKEY_LOCAL_MACHINE, EnvironmentKey, 'Path', ExistingPath) then
      RaiseException('Could not update the system PATH.');
    BroadcastEnvironmentChange;
  end;
end;

procedure RemoveInstallDirectoryFromSystemPath;
var
  ExistingPath, RemainingPath, CurrentEntry, UpdatedPath: string;
  SeparatorPosition: Integer;
begin
  if not RegQueryStringValue(HKEY_LOCAL_MACHINE, EnvironmentKey, 'Path', ExistingPath) then
    Exit;

  RemainingPath := ExistingPath;
  UpdatedPath := '';
  while RemainingPath <> '' do
  begin
    SeparatorPosition := Pos(';', RemainingPath);
    if SeparatorPosition = 0 then
    begin
      CurrentEntry := RemainingPath;
      RemainingPath := '';
    end
    else
    begin
      CurrentEntry := Copy(RemainingPath, 1, SeparatorPosition - 1);
      Delete(RemainingPath, 1, SeparatorPosition);
    end;
    if (CompareText(Trim(CurrentEntry), ExpandConstant('{app}')) <> 0) and
       (Trim(CurrentEntry) <> '') then
    begin
      if UpdatedPath <> '' then
        UpdatedPath := UpdatedPath + ';';
      UpdatedPath := UpdatedPath + CurrentEntry;
    end;
  end;
  if not RegWriteExpandStringValue(HKEY_LOCAL_MACHINE, EnvironmentKey, 'Path', UpdatedPath) then
    RaiseException('Could not remove the installation folder from the system PATH.');
  BroadcastEnvironmentChange;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    AddInstallDirectoryToSystemPath;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RemoveInstallDirectoryFromSystemPath;
end;
