# Generate Complete Scene Inventory CSV
$scenes = Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.unity'
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\COMPLETE_SCENE_INVENTORY.csv"

$header = "Path,GUID,SizeBytes,HasMeta,InBuildSettings,BuildIndex,SceneType,ReferencedPrefabs,ReferencedScripts,MissingScripts,Notes"
$lines = @($header)

foreach ($scene in $scenes) {
    $path = $scene.FullName
    $relPath = $path.Replace('C:\FFNOVA\', '')
    $size = $scene.Length
    
    # Get GUID from meta file
    $metaPath = "$path.meta"
    $guid = ""
    if (Test-Path $metaPath) {
        $metaContent = Get-Content $metaPath -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $guid = $matches[1]
        }
    }
    
    $hasMeta = (Test-Path $metaPath)
    $hasMetaStr = if ($hasMeta) { "True" } else { "False" }
    
    # Check if in build settings (simplified - would need to parse EditorBuildSettings.asset)
    $inBuildSettings = "Unknown"
    $buildIndex = ""
    
    # Classify scene type
    $sceneType = "Unknown"
    $name = $scene.Name
    if ($name -like "Launcher*") { $sceneType = "Startup/Launcher" }
    elseif ($name -like "*Loading*") { $sceneType = "Loading" }
    elseif ($name -like "*FrontEnd*") { $sceneType = "Frontend/MainMenu" }
    elseif ($name -like "*Hotupdater*") { $sceneType = "HotUpdate" }
    elseif ($name -like "*WaitingIsland*") { $sceneType = "WaitingLobby" }
    elseif ($name -like "*Workshop*") { $sceneType = "Workshop/Creative" }
    elseif ($name -like "*BattleRoyale*") { $sceneType = "BattleRoyale" }
    elseif ($name -like "*TDM*" -or $name -like "*CS*") { $sceneType = "TeamDeathmatch" }
    elseif ($name -like "*Control*") { $sceneType = "Control/Domination" }
    elseif ($name -like "*ArmsRace*") { $sceneType = "ArmsRace" }
    elseif ($name -like "*Zombie*") { $sceneType = "Zombie/Survival" }
    elseif ($name -like "*Escort*") { $sceneType = "Escort" }
    elseif ($name -like "*FateRoyale*") { $sceneType = "FateRoyale" }
    elseif ($name -like "*SpeedRoyale*") { $sceneType = "SpeedRoyale" }
    elseif ($name -like "*Reaper*") { $sceneType = "Reaper" }
    elseif ($name -like "*HookBrick*") { $sceneType = "HookBrick" }
    elseif ($name -like "*Token*") { $sceneType = "Token" }
    elseif ($name -like "*TK*") { $sceneType = "TK" }
    elseif ($name -like "*Banknote*") { $sceneType = "Banknote" }
    elseif ($name -like "*ADS*") { $sceneType = "ADS" }
    elseif ($name -like "*ClothTest*") { $sceneType = "Test" }
    elseif ($name -like "*Workshop*") { $sceneType = "Workshop" }
    elseif ($name -like "*SplitScenes*") { $sceneType = "BattleSplit/Tile" }
    elseif ($name -like "*LS*") { $sceneType = "BattleSplit/Lighting" }
    elseif ($name -like "*PS*") { $sceneType = "BattleSplit/Physics" }
    elseif ($name -like "*SS*") { $sceneType = "BattleSplit/Static" }
    else { $sceneType = "Other/Unclassified" }
    
    $line = "`"$relPath`",$guid,$size,$hasMetaStr,$inBuildSettings,$buildIndex,$sceneType,,,,,"
    $lines += $line
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output with $($scenes.Count) scenes"