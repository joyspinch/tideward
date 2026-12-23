param([string]$Name,[string]$Size)
$ErrorActionPreference='Stop'
$source="$PSScriptRoot/../../source"
$prompt=(Get-Content "$source/style.txt" -Raw)+(Get-Content "$source/$Name.txt" -Raw)
& "$HOME/.codex/skills/local-image2/scripts/image2.ps1" edit --image "$source/$Name-ref.png" --model gpt-image-2 --no-augment --quality high --size $Size --prompt $prompt --out "$source/$Name.png" --force

