# Generate Script GUID Reference Audit CSV
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\SCRIPT_GUID_REFERENCE_AUDIT.csv"

$header = "ReferencingFile,ReferencingGUID,ReferencedScriptGUID,ReferencedScriptName,ReferenceType,Context,IsValid,Resolution,Notes"
$lines = @($header)

# Get all scene files
$scenes = Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.unity'
# Get all prefab files
$prefabs = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.prefab'

# Build script GUID to name mapping
$scriptGuidMap = @{}
$scripts = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs'
foreach ($script in $scripts) {
    $metaPath = "$($_.FullName).meta"
    if (Test-Path $metaPath) {
        $metaContent = Get-Content $metaPath -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $guid = $matches[1]
            $name = $_.Name.Replace('.cs', '')
            $scriptGuidMap[$guid] = $_.Name
        }
    }
}

# Check scenes for script references
$checked = 0
foreach ($scene in $scenes) {
    $content = Get-Content $scene.FullName -Raw
    $scenePath = $scene.FullName.Replace('C:\FFNOVA\', '')
    
    # Find m_Script references with GUIDs
    $matches = [regex]::Matches($content, 'm_Script: \{fileID: \d+, guid: ([a-f0-9]{32}), type: 3\}')
    foreach ($match in $matches) {
        $refGuid = $matches[1].Groups[1].Value
        $referencedName = $scriptGuidMap[$refGuid]
        if (-not $referencedName) { $referencedName = "UNKNOWN_GUID" }
        
        $isValid = $scriptGuidMap.ContainsKey($refGuid)
        $resolution = if ($isValid) { "Valid" } else { "MISSING - GUID not found in project" }
        
        $lines += "`"$scene.FullName.Replace('C:\FFNOVA\', '')`",$refGuid,$referencedName,Scene,m_Script,$isValid,$resolution,"
    }
    $checked++
    if ($checked % 100 -eq 0) { Write-Host "Processed $checked scenes..." }
}

# Check prefabs for script references (sample first 500 for performance)
$checked = 0
foreach ($prefab in $prefabs) {
    $content = Get-Content $prefab.FullName -Raw
    $prefabPath = $prefab.FullName.Replace('C:\FFNOVA\', '')
    
    $matches = [regex]::Matches($prefabContent, 'm_Script: \{fileID: \d+, guid: ([a-f0-9]{32}), type: 3\}')
    foreach ($match in $matches) {
        $refGuid = $matches[1].Groups[1].Value
        $referencedName = $scriptGuidMap[$refGuid]
        if (-not $referencedName) { $referencedName = "UNKNOWN_GUID" }
        
        $isValid = $scriptGuidMap.ContainsKey($refGuid)
        $resolution = if ($isValid) { "Valid" } else { "MISSING - GUID not found in project" }
        
        $lines += "`"$prefabPath`",$refGuid,$referencedName,Prefab,m_Script,$isValid,$resolution,"
    }
    $checked++
    if ($checked % 100 -eq 0) { Write-Host "Processed $checked prefabs..." }
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"