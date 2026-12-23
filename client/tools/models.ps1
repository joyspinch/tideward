param([string]$Sdk=$env:ZAN_HOME)
$ErrorActionPreference='Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
& "$PSScriptRoot/pipes.ps1"
& "$Sdk/build/zanc.exe" "$dir/client/tests/ModelCheck.zan" "$dir/client/src/Forge.zan" "$dir/client/src/SpellForms.zan" "$dir/client/src/Breakers.zan" "$dir/client/src/Footing.zan" "$dir/client/src/Paving.zan" "$dir/client/src/PineForms.zan" "$dir/client/src/RidgeForms.zan" "$dir/client/src/Valley.zan" "$dir/client/src/Battle.zan" "$dir/client/src/SkillPlan.zan" "$dir/client/src/Motion.zan" "$dir/client/src/CombatSound.zan" "$dir/client/src/Rules.zan" "$dir/client/src/Tactics.zan" "$dir/client/src/Relic.zan" "$dir/client/src/FaceRig.zan" "$dir/client/src/Cloak.zan" "$dir/build/PipeAssets.zan" --auto-stdlib --package-project $Sdk -o "$dir/build/ModelCheck.exe"
if($LASTEXITCODE){throw 'Geometry compile failed'}
$log=& "$dir/build/ModelCheck.exe"
$log
if($LASTEXITCODE -or $log -notcontains 'verified'){throw 'Geometry validation failed'}
