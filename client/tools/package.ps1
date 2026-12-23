param([string]$Output='Tideward-Windows.zip')
$ErrorActionPreference='Stop'
$dir=[IO.Path]::GetFullPath("$PSScriptRoot/../..")
$files=@("$dir/build/Tideward.exe")
Compress-Archive -LiteralPath $files -DestinationPath "$dir/$Output" -Force
$bundle=[IO.Compression.ZipFile]::OpenRead("$dir/$Output")
try{
    if($bundle.Entries.Count -ne $files.Count){throw 'Incomplete archive'}
    foreach($file in $files){
        $entry=$bundle.GetEntry([IO.Path]::GetFileName($file))
        $stream=$entry.Open()
        try{if((Get-FileHash -InputStream $stream).Hash -ne (Get-FileHash -LiteralPath $file).Hash){throw "Mismatch in $file"}}finally{$stream.Dispose()}
    }
}finally{$bundle.Dispose()}
Write-Output "Verified $Output"
