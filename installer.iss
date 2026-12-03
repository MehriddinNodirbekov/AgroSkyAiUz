; Inno Setup (bepul): https://jrsoftware.org/isinfo.php  -> shu faylni oching, Build > Compile
; Avval build_exe.bat ni ishga tushiring.
[Setup]
AppName=AgroSky AI
AppVersion=3.3.1
AppPublisher=AgroSky AI
DefaultDirName={autopf}\AgroSky AI
DefaultGroupName=AgroSky AI
OutputBaseFilename=AgroSky-AI-Setup
SetupIconFile=assets\agrosky.ico
UninstallDisplayIcon={app}\AgroSky.exe
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
Source: "dist\AgroSky\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autodesktop}\AgroSky AI"; Filename: "{app}\AgroSky.exe"
Name: "{autodesktop}\AgroSky AI (telefon/LAN)"; Filename: "{app}\AgroSky.exe"; Parameters: "--lan"
Name: "{group}\AgroSky AI"; Filename: "{app}\AgroSky.exe"

[Run]
Filename: "{app}\AgroSky.exe"; Description: "AgroSky AI ni ishga tushirish"; Flags: nowait postinstall skipifsilent
