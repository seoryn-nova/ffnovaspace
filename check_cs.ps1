$files = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Select-Object -ExpandProperty FullName
Write-Host "Total C# files: $($files.Count)"
foreach ($f in $files) {
    $content = Get-Content $f -Raw
    if ($content -match 'namespace FFNOVA') {
        Write-Host "OK: $f"
    } else {
        Write-Host "NO NAMESPACE: $f"
    }
}