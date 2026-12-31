; اسکریپت Inno Setup برای ساخت نصب‌کننده‌ی WMS
; پیش‌نیاز: Inno Setup 6 (https://jrsoftware.org/isdl.php)
; ساخت:  iscc installer.iss
; خروجی:  dist\WMS-Setup-1.0.0.exe

#define MyAppName "سامانه مدیریت تولید و انبار نوشیدنی"
#define MyAppShortName "WMS"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "WMS"
#define MyAppExeName "WMS.exe"

[Setup]
AppId={{8F3C2A71-5B4D-4E9A-9C1E-7D2B6A4F0C33}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppShortName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=WMS-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; زبان فارسی برای رابط نصب‌کننده (در صورت نبود، انگلیسی)
; Languages: Persian

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "ایجاد میانبر در دسکتاپ"; GroupDescription: "میانبرها:"; Flags: checkedonce
Name: "startmenuicon"; Description: "ایجاد میانبر در منوی استارت"; GroupDescription: "میانبرها:"; Flags: checkedonce

[Files]
Source: "dist\WMS.exe"; DestDir: "{app}"; Flags: ignoreversion
; فایل‌های همراه (در صورت نیاز به‌صورت جداگانه)
; Source: "assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\حذف {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "اجرای برنامه"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\backups"
