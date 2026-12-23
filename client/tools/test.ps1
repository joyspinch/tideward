param([string]$Sdk=$env:ZAN_HOME)
$ErrorActionPreference='Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
New-Item -ItemType Directory -Force "$dir/build" | Out-Null
& "$Sdk/build/zanc.exe" "$dir/client/tests/Checks.zan" "$dir/client/tests/MatchScript.zan" "$dir/client/tests/CombatChecks.zan" "$dir/client/tests/FocusSurvey.zan" "$dir/client/src/Battle.zan" "$dir/client/src/SkillPlan.zan" "$dir/client/src/Motion.zan" "$dir/client/src/CombatSound.zan" "$dir/client/src/Rules.zan" "$dir/client/src/Tactics.zan" "$dir/client/src/Relic.zan" "$dir/client/src/Valley.zan" "$dir/client/src/Camera.zan" "$dir/client/src/Gallery.zan" --auto-stdlib -o "$dir/build/Checks.exe"
if($LASTEXITCODE){ throw 'Test compile failed' }
$log = & "$dir/build/Checks.exe"
$log
if($LASTEXITCODE -or $log -notcontains 'failures=0'){throw 'Match test failed'}


