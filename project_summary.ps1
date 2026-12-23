Write-Host '=== FFNOVA 1.62.2 PROJECT STRUCTURE ==='
Write-Host ''

Write-Host 'C# Scripts:'
$csFiles = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs'
$csFiles | Group-Object { $_.Directory.Name } | ForEach-Object { Write-Host "  $($_.Name): $($_.Count) files" }

Write-Host ''
Write-Host 'Total C# files: ' + $csFiles.Count

Write-Host ''
Write-Host 'Unity Scenes:'
$sceneCount = (Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.unity').Count
Write-Host "  Total: $sceneCount scenes"

Write-Host ''
Write-Host 'Unity Assets:'
$assetDirs = Get-ChildItem 'C:\FFNOVA\Assets' -Directory
foreach ($dir in $assetDirs) {
    $count = (Get-ChildItem $dir.FullName -File).Count
    Write-Host "  $($dir.Name): $count files"
}

Write-Host ''
Write-Host 'Backend Go Files:'
$goCount = (Get-ChildItem 'C:\FFNOVA\Backend\Server' -Recurse -Filter '*.go').Count
Write-Host "  Total: $goCount .go files"

Write-Host ''
Write-Host 'Protocol Files:'
$protoCount = (Get-ChildItem 'C:\FFNOVA\Backend\protocol' -Filter '*.proto').Count
Write-Host "  Total: $protoCount .proto files"

Write-Host ''
Write-Host 'Reports:'
$reportCount = (Get-ChildItem 'C:\FFNOVA\Reports\FFNOVA' -Filter '*.md').Count
Write-Host "  Total: $reportCount reports"

Write-Host ''
Write-Host 'Native Binaries:'
$binaries = Get-ChildItem 'C:\FFNOVA' -Filter '*.so'
foreach ($bin in $binaries) {
    Write-Host "  $($bin.Name): $([math]::Round($bin.Length / 1MB, 1)) MB"
}

Write-Host ''
Write-Host 'Ghidra Project DB:'
$ghidraDb = Get-Item 'C:\FFNOVA\Ghidra_Projects\FFNOVA_1.62.2\FFNOVA_1.62.2.rep\idata\00\~00000001.db\db.1.gbf'
if ($ghidraDb) {
    Write-Host "  Database: $([math]::Round($ghidraDb.Length / 1MB, 1)) MB"
}