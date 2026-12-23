param([string]$Sdk=$env:ZAN_HOME)
$ErrorActionPreference = 'Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir = [IO.Path]::GetFullPath("$PSScriptRoot/../..")
$out = "$dir/build"
New-Item -ItemType Directory -Force $out | Out-Null
$files = @("$dir/client/src/main.zan") + @(Get-ChildItem "$dir/client/src" -Filter *.zan -File | Where-Object { $_.Name -ne 'main.zan' } | Sort-Object Name | ForEach-Object { $_.FullName })
& "$PSScriptRoot/pipes.ps1"
& python "$PSScriptRoot/pack_textures.py"
if($LASTEXITCODE){throw "Texture packing failed"}
& "$Sdk/build/zanc.exe" @files "$dir/build/PipeAssets.zan" --auto-stdlib --package-project $Sdk -Os --strip --link-mode static --embed "$out/textures=assets" --embed "$dir/client/sfx=sfx" --subsystem windows --icon "$dir/client/assets/icon.png" -o "$out/Tideward.exe"
if ($LASTEXITCODE) { throw "zanc failed ($LASTEXITCODE)" }
Write-Host "Built $out/Tideward.exe"


