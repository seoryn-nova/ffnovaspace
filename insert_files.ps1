$csprojPath = "C:\FFNOVA\Assembly-CSharp.csproj"
$insertFile = "C:\FFNOVA\ffnova_files.txt"

$content = Get-Content $csprojPath -Raw
$insertContent = Get-Content $insertFile -Raw

# Find the position after the last Compile Include (ZombieWanderingSpawnPoint.cs)
$marker = '    <Compile Include="Assets\Scripts\ZombieWanderingSpawnPoint.cs" />'
$index = $content.IndexOf($marker)
if ($index -eq -1) {
    Write-Host "ERROR: Marker not found!"
    exit 1
}

# Position after the marker line
$insertPos = $index + $marker.Length

# Insert the new content with proper newline
$newContent = $content.Substring(0, $insertPos) + "`n" + $insertContent + "`n" + $content.Substring($insertPos)

# Write back
[System.IO.File]::WriteAllText($csprojPath, $newContent)
Write-Host "Successfully inserted 29 FFNOVA files into csproj"