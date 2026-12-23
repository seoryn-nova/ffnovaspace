# Generate NavMesh and Gameplay Map Readiness CSV
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\NAVMESH_AND_GAMEPLAY_MAP_READINESS.csv"

$header = "ScenePath,SceneGUID,HasNavMeshData,HasNavMeshComponents,HasSpawnPoints,HasPlayerSpawnSystem,HasMatchBoundaries,HasBotNavDependencies,HasNavMeshAssets,NavMeshBaked,Notes"
$lines = @($header)

# Get all gameplay scenes (exclude test/utility scenes)
$scenes = Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.unity' | Where-Object { 
    $_.Name -like '*PVP*' -or $_.Name -like '*Launcher*' -or $_.Name -like '*WaitingIsland*' -or $_.Name -like '*Workshop*'
}

foreach ($scene in $scenes) {
    $path = $scene.FullName
    $relPath = $path.Replace('C:\FFNOVA\', '')
    $content = Get-Content $path -Raw
    
    # Get GUID from meta
    $metaPath = "$path.meta"
    $guid = ""
    if (Test-Path "$path.meta") {
        $metaContent = Get-Content "$path.meta" -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $guid = $matches[1]
        }
    }
    
    # Check for NavMesh data
    $hasNavMeshData = $content -match 'NavMeshData' -or $content -match 'NavMeshSettings'
    $hasNavMeshComponents = $content -match 'NavMeshAgent' -or $content -match 'NavMeshSurface' -or $content -match 'NavMeshModifier'
    
    # Check for spawn points
    $hasSpawnPoints = $content -match 'PlayerSpawnPoint' -or $content -match 'SpawnPoint'
    $hasPlayerSpawnSystem = $content -match 'PlayerSpawnPoint'
    
    # Check for match boundaries
    $hasMatchBoundaries = $content -match 'BattleZone' -or $content -match 'SafeZone' -or $content -match 'Zone'
    
    # Check for bot navigation dependencies
    $hasBotNavDependencies = $content -match 'BotController' -or $content -match 'NavMeshAgent'
    
    # Check for NavMesh assets (.navmesh files or similar)
    $hasNavMeshAssets = $content -match '\.navmesh' -or $content -match 'NavMeshData'
    
    # Check if NavMesh appears baked (has serialized NavMeshData)
    $navMeshBaked = if ($hasNavMeshData -and $content -match 'm_NavMeshData') { "True" } else { "False" }
    
    # Notes
    $notes = ""
    if ($path -like "*Launcher*") { $notes = "Launcher scene - no gameplay NavMesh needed" }
    elseif ($path -like "*WaitingIsland*") { $notes = "Waiting island - minimal NavMesh" }
    elseif ($path -like "*Workshop*") { $notes = "Workshop/Creative mode" }
    elseif ($path -like "*BattleRoyale*") { $notes = "Battle Royale map - requires full NavMesh" }
    elseif ($path -like "*BattleSplitScenes*") { $notes = "Split scene tile - part of larger map" }
    elseif ($path -like "*Sonoran*") { $notes = "Sonoran map" }
    elseif ($path -like "*Paradise*") { $notes = "Paradise map" }
    elseif ($path -like "*Azores*") { $notes = "Azores map" }
    elseif ($path -like "*Sonoran*") { $notes = "Sonoran map" }
    else { $notes = "" }
    
    $line = "`"$relPath`",$guid,$hasNavMeshData,$hasNavMeshComponents,$hasSpawnPoints,$hasPlayerSpawnSystem,$hasMatchBoundaries,$hasBotNavDependencies,$hasNavMeshAssets,$navMeshBaked,`"$notes`""
    $lines += $line
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"