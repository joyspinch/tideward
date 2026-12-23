# Embed the same source files consumed by zan-model studio and inspect.
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
New-Item -ItemType Directory -Force "$root/build" | Out-Null
$code=foreach($file in Get-ChildItem "$root/client/models" -Filter *.pipe -File | Sort-Object Name){
    $lines=Get-Content -LiteralPath $file.FullName | Where-Object {$_ -and $_ -notmatch '^\s*#'}
    '    public static string '+$file.BaseName+'(){return "'+($lines -join '\n')+'";}'
}
@('public class PipeAssets {')+$code+@('}') | Set-Content -Encoding utf8 "$root/build/PipeAssets.zan"
