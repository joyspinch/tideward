@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist "build\Tideward.exe" (
    cd /d "build" || exit /b 1
    start "" "Tideward.exe"
    exit /b
)
if not exist "Tideward-Windows.zip" (
    echo Missing Tideward-Windows.zip. Run client\tools\build.ps1 to build the game.
    exit /b 1
)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.IO.Compression.FileSystem; $zip=[IO.Compression.ZipFile]::OpenRead('Tideward-Windows.zip'); try { $null=[IO.Directory]::CreateDirectory('build\portable'); [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('Tideward.exe'),'build\portable\Tideward.exe',$true) } finally { $zip.Dispose() }"
if errorlevel 1 exit /b 1
cd /d "build\portable" || exit /b 1
start "" "Tideward.exe"
