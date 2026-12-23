param([string]$Name)
$ErrorActionPreference='Stop'
$source="$PSScriptRoot/../../source"
$prompt=Get-Content "$source/$Name.txt" -Raw
& "$HOME/.codex/skills/local-image2/scripts/image2.ps1" edit --image "$source/$Name-ref.png" --model gpt-image-2 --no-augment --quality high --size 2048x2048 --prompt $prompt --out "$source/$Name.png" --force
