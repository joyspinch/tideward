param([string]$Sdk=$env:ZAN_HOME,[switch]$Breach)
$ErrorActionPreference='Stop'
if (!$Sdk) { $Sdk = [IO.Path]::GetFullPath("$PSScriptRoot/../../../../zan-lang") }
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
New-Item -ItemType Directory -Force "$dir/build" | Out-Null
$src=@('Battle','SkillPlan','Motion','CombatSound','Relic','Valley','Rules','Tactics') | ForEach-Object {"$dir/client/src/$_.zan"}
& "$Sdk/build/zanc.exe" "$dir/client/tests/CrownSurvey.zan" "$dir/client/tests/MatchScript.zan" @src --auto-stdlib -o "$dir/build/CrownSurvey.exe"
if($LASTEXITCODE){throw 'Crown survey compile failed'}
if($Breach){
    $jobs=foreach($i in 0..7){
        Start-Process -FilePath "$dir/build/CrownSurvey.exe" -WindowStyle Hidden -PassThru `
            -Environment @{TIDE_BREACH="$i"} -RedirectStandardOutput "$dir/build/breach-$i.csv"
    }
    $rows=foreach($i in 0..7){
        $jobs[$i].WaitForExit()
        $batch=Get-Content -LiteralPath "$dir/build/breach-$i.csv"
        if($jobs[$i].ExitCode -or $batch.Count -ne $(if($i%4 -lt 2){18}else{12})){throw "Incomplete breach group $i"}
        $batch
    }
    @('alt,active,group,tempo,size,script,endTick,winner,exposed,cap,erosion,tideKill,heroLoss,lastRole') + $rows |
        Set-Content -Encoding utf8 "$dir/build/breach.csv"
    Write-Output 'Verified 120 core finishes'
    return
}
$survey=& "$dir/build/CrownSurvey.exe"
if($LASTEXITCODE -or $survey.Count -ne 37){throw 'Incomplete crown survey'}
$survey | Set-Content -Encoding utf8 "$dir/build/crown.csv"
Write-Output 'Verified 36 crown matches'
