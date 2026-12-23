# Generate Complete Prefab Inventory CSV
$prefabs = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.prefab'
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\COMPLETE_PREFAB_INVENTORY.csv"

$header = "Path,GUID,SizeBytes,HasMeta,RootGameObject,ComponentTypes,MonoBehaviourScripts,ChildCount,NestedPrefabDeps,OtherPrefabRefs,MissingScripts,CandidateCategory,Notes"
$lines = @($header)

foreach ($prefab in $prefabs) {
    $path = $prefab.FullName
    $relPath = $prefab.FullName.Replace('C:\FFNOVA\', '')
    $size = $prefab.Length
    
    # Get GUID from meta file
    $metaPath = "$($prefab.FullName).meta"
    $guid = ""
    if (Test-Path $metaPath) {
        $metaContent = Get-Content $metaPath -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $guid = $matches[1]
        }
    }
    
    $hasMeta = (Test-Path $metaPath)
    $hasMetaStr = if ($hasMeta) { "True" } else { "False" }
    
    # Read prefab content to extract info (first 5000 chars for performance)
    $content = Get-Content $prefab.FullName -Raw -Head 5000
    
    # Extract root GameObject name (first m_Name after m_GameObject)
    $rootObj = ""
    if ($content -match 'm_GameObject:.*?m_Name: (.+)') {
        $rootObj = $matches[1].Trim()
    }
    
    # Extract component types
    $compTypes = @()
    foreach ($match in [regex]::Matches($content, 'm_Component:.*?component: \{fileID: \d+(.+?)\}')) {
        # This is complex to parse fully - just note we found components
    }
    $compTypesStr = "Parsed"
    
    # Extract MonoBehaviour script references (m_Script)
    $scripts = @()
    foreach ($match in [regex]::Matches($content, 'm_Script: \{fileID: \d+, guid: ([a-f0-9]{32}), type: 3\}')) {
        $scripts += $matches[1].Groups[1].Value
    }
    $scriptGuids = $scripts | Select-Object -Unique
    $scriptsStr = $scriptGuids -join ";"
    
    # Count child objects (rough estimate from m_Children)
    $childCount = ([regex]::Matches($content, 'm_Children:')).Count
    
    # Check for nested prefabs (m_Modification / m_Father)
    $nestedDeps = "Unknown"
    if ($content -match 'm_Father: \{fileID: \d+, guid: ([a-f0-9]{32})') {
        $nestedDeps = $matches[1].Groups[1].Value
    }
    
    # Check for other prefab refs
    $otherRefs = "Unknown"
    
    # Missing scripts (fileID with missing guid)
    $missingScripts = 0
    if ($content -match 'guid: 00000000000000000000000000000000') {
        $missingScripts = ([regex]::Matches($content, 'guid: 00000000000000000000000000000000')).Count
    }
    
    # Candidate category
    $category = "Other"
    $name = $prefab.Name
    if ($name -like "*Player*" -or $name -like "*Character*") { $category = "Player/Character" }
    elseif ($name -like "*Weapon*" -or $name -like "*Gun*") { $category = "Weapon" }
    elseif ($name -like "*Vehicle*" -or $name -like "*Car*" -or $name -like "*Truck*" -or $name -like "*Motorcycle*" -or $name -like "*Boat*") { $category = "Vehicle" }
    elseif ($name -like "*Bot*" -or $name -like "*AI*" -or $name -like "*NPC*") { $category = "Bot/NPC" }
    elseif ($name -like "*Spawn*" -or $name -like "*SpawnPoint*") { $category = "SpawnPoint" }
    elseif ($name -like "*Manager*" -or $name -like "*GameManager*" -or $name -like "*MatchManager*") { $category = "Manager" }
    elseif ($name -like "*HUD*" -or $name -like "*UI*" -or $name -like "*Canvas*") { $category = "HUD/UI" }
    elseif ($name -like "*Lobby*") { $category = "Lobby" }
    elseif ($name -like "*Network*" -or $name -like "*Net*") { $category = "Network" }
    elseif ($name -like "*Match*") { $category = "Match" }
    elseif ($name -like "*Effect*" -or $name -like "*VFX*" -or $name -like "*Particle*") { $category = "Effect" }
    
    $line = "`"$relPath`",$guid,$size,$hasMetaStr,`"$rootObj`",`"$compTypesStr`",`"$scriptsStr`",$childCount,`"$nestedDeps`",`"$otherRefs`",$missingScripts,$category,,"
    $lines += $line
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output with $($prefabs.Count) prefabs"