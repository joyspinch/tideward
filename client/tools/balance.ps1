param([string]$Sdk=$env:ZAN_HOME)
$ErrorActionPreference='Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
New-Item -ItemType Directory -Force "$dir/build" | Out-Null
$src=@('Battle','SkillPlan','Motion','CombatSound','Relic','Valley','Rules','Tactics') | ForEach-Object {"$dir/client/src/$_.zan"}
& "$Sdk/build/zanc.exe" "$dir/client/tests/Balance.zan" @src --auto-stdlib -o "$dir/build/Balance.exe"
if($LASTEXITCODE){throw 'balance compile failed'}
$rows=& "$dir/build/Balance.exe"
if($LASTEXITCODE -or $rows.Count -ne 2692 -or $rows[337] -ne $rows[0] -or $rows[674] -ne $rows[0] -or $rows[1011] -ne $rows[0]){throw 'incomplete skirmishes'}
$rows[0..336] | Set-Content -Encoding utf8 "$dir/build/current.csv"
$rows[337..673] | Set-Content -Encoding utf8 "$dir/build/spread.csv"
$rows[674..1010] | Set-Content -Encoding utf8 "$dir/build/teams.csv"
$rows[1011..2691] | Set-Content -Encoding utf8 "$dir/build/expedition.csv"
& "$Sdk/build/zanc.exe" "$dir/client/tests/DefenseSurvey.zan" "$dir/client/tests/MatchScript.zan" @src --auto-stdlib -o "$dir/build/DefenseSurvey.exe"
if($LASTEXITCODE){throw 'whole-match survey compile failed'}
$survey=& "$dir/build/DefenseSurvey.exe"
if($LASTEXITCODE -or $survey.Count -ne 19){throw 'incomplete whole-match survey'}
$survey | Set-Content -Encoding utf8 "$dir/build/defense.csv"
& "$Sdk/build/zanc.exe" "$dir/client/tests/PaceSurvey.zan" "$dir/client/tests/MatchScript.zan" @src --auto-stdlib -o "$dir/build/PaceSurvey.exe"
if($LASTEXITCODE){throw 'pace survey compile failed'}
$pace=& "$dir/build/PaceSurvey.exe"
if($LASTEXITCODE -or $pace.Count -ne 58 -or $pace[19] -ne $pace[0] -or $pace[38] -ne $pace[0] -or $pace[48] -ne $pace[0]){throw 'incomplete pace survey'}
$pace[0..18] | Set-Content -Encoding utf8 "$dir/build/pace.csv"
$pace[19..37] | Set-Content -Encoding utf8 "$dir/build/pace-expert.csv"
$pace[38..47] | Set-Content -Encoding utf8 "$dir/build/pace-extra.csv"
$pace[48..57] | Set-Content -Encoding utf8 "$dir/build/pace-extra-expert.csv"
