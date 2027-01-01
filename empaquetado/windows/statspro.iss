; Instalador de Windows (US-109, AC9): toma la carpeta que arma PyInstaller y la empaqueta en un .exe.
; Lo compila release.yml con el Inno Setup que trae windows-latest:
;   ISCC.exe /DVersion=1.2.0 /DCarpetaApp=<dist\StatsPro> /DWebView2=<MicrosoftEdgeWebview2Setup.exe> /DSalida=<dist>
;            empaquetado\windows\statspro.iss
; Las rutas se pasan absolutas: Inno Setup resuelve las relativas desde la carpeta de este archivo.
;
; Desinstalar borra la app, pero NO ~/.statspro/ (la base del usuario): una reinstalacion o una version nueva
; encuentran los datos donde estaban.

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef CarpetaApp
  #error Falta /DCarpetaApp=<carpeta que arma PyInstaller>
#endif
#ifndef WebView2
  #error Falta /DWebView2=<instalador chico de WebView2, de Microsoft>
#endif
#ifndef Salida
  #define Salida "."
#endif

[Setup]
; Identifica la app entre versiones: con el mismo AppId, instalar una version nueva reemplaza la anterior.
; No cambiarlo nunca.
AppId={{7DCE0765-B57B-4574-821B-82DD8A778A6A}
AppName=StatsPro
AppVersion={#Version}
AppPublisher=StatsPro
AppPublisherURL=https://github.com/nicopinera/app_estadisticas
DefaultDirName={autopf}\StatsPro
DefaultGroupName=StatsPro
DisableProgramGroupPage=yes
; Pregunta si instalar para todos (pide admin) o solo para este usuario (no pide admin)
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Salida}
OutputBaseFilename=StatsPro-{#Version}-windows-x64-instalador
UninstallDisplayIcon={app}\StatsPro.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Una version anterior puede tener bibliotecas que la nueva ya no usa
Type: filesandordirs; Name: "{app}\_internal"
; Hasta la v1.1.0 la app era de Flet: se borra lo que dejaba, y nada mas. flutter_windows.dll va ultimo: es la marca
Type: filesandordirs; Name: "{app}\app"; Check: EraDeFlet
Type: filesandordirs; Name: "{app}\data"; Check: EraDeFlet
Type: filesandordirs; Name: "{app}\DLLs"; Check: EraDeFlet
Type: filesandordirs; Name: "{app}\Lib"; Check: EraDeFlet
Type: filesandordirs; Name: "{app}\site-packages"; Check: EraDeFlet
Type: files; Name: "{app}\*_plugin.dll"; Check: EraDeFlet
Type: files; Name: "{app}\dart*.dll"; Check: EraDeFlet
Type: files; Name: "{app}\python3*.dll"; Check: EraDeFlet
Type: files; Name: "{app}\msvcp140.dll"; Check: EraDeFlet
Type: files; Name: "{app}\vcruntime140*.dll"; Check: EraDeFlet
Type: files; Name: "{app}\flutter_windows.dll"; Check: EraDeFlet

[Files]
Source: "{#CarpetaApp}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#WebView2}"; DestDir: "{tmp}"; DestName: "webview2.exe"; Flags: deleteafterinstall; Check: FaltaWebView2

[Icons]
Name: "{autoprograms}\StatsPro"; Filename: "{app}\StatsPro.exe"
Name: "{autodesktop}\StatsPro"; Filename: "{app}\StatsPro.exe"; Tasks: escritorio

[Run]
; La ventana de la app usa WebView2. Windows 11 ya lo trae; si falta, se instala solo y sin preguntar. Necesita internet:
; si no hay, la app lo explica al abrirla
Filename: "{tmp}\webview2.exe"; Parameters: "/silent /install"; StatusMsg: "Instalando un componente de Microsoft que usa StatsPro..."; Check: FaltaWebView2
Filename: "{app}\StatsPro.exe"; Description: "{cm:LaunchProgram,StatsPro}"; Flags: nowait postinstall skipifsilent

[Code]
const
  WebView2 = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function HayVersion(Raiz: Integer; Clave: String): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(Raiz, Clave, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
end;

// Las dos claves que documenta Microsoft: instalado para todos o solo para este usuario
function FaltaWebView2: Boolean;
begin
  Result := not (HayVersion(HKLM, 'SOFTWARE\WOW6432Node\' + WebView2) or HayVersion(HKCU, 'Software\' + WebView2));
end;

function EraDeFlet: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\flutter_windows.dll'));
end;
