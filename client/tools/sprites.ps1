param([string]$Sdk=$env:ZAN_HOME)
$ErrorActionPreference='Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
Push-Location -LiteralPath $dir
try {
    New-Item -ItemType Directory -Force "$dir/build" | Out-Null
    & python "$PSScriptRoot/pack_textures.py"
    if($LASTEXITCODE){throw 'Texture packing failed'}
    & "$Sdk/build/zanc.exe" "$dir/client/tests/SpriteChecks.zan" "$dir/client/src/SpriteBank.zan" --auto-stdlib --package-project $Sdk --embed "$dir/build/textures=assets" -o "$dir/build/SpriteChecks.exe"
    if($LASTEXITCODE){throw 'Sprite test compile failed'}
    $log=& "$dir/build/SpriteChecks.exe"
    $log
    if($LASTEXITCODE -or $log -notmatch 'Frames=640 alpha mismatches=0'){throw 'Sprite validation failed'}
} finally {
    Pop-Location
}
