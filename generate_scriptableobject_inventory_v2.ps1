# Generate ScriptableObject Inventory CSV - Improved
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\SCRIPTABLEOBJECT_INVENTORY.csv"

$header = "ClassName,ScriptPath,ScriptGUID,Namespace,IsScriptableObject,HasCreateAssetMenu,InstanceCount,InstancePaths,AssetFilePaths,Notes"
$lines = @($header)

# First, find all classes that inherit from ScriptableObject
$scripts = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Where-Object { 
    $_.FullName -like '*FFNOVA*' -or $_.FullName -like '*Core*' -or $_.FullName -like '*Networking*' -or $_.FullName -like '*Protocol*' -or $_.FullName -like '*Bootstrap*' 
}

$soClasses = @()

foreach ($script in $scripts) {
    $relPath = $script.FullName.Replace('C:\FFNOVA\', '')
    $content = Get-Content $script.FullName -Raw
    
    # Get script GUID
    $metaPath = "$($script.FullName).meta"
    $scriptGuid = ""
    if (Test-Path "$($script.FullName).meta") {
        $metaContent = Get-Content "$($script.FullName).meta" -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $scriptGuid = $matches[1]
        }
    }
    
    # Extract namespace
    $namespace = ""
    if ($content -match 'namespace\s+([\w.]+)') {
        $namespace = $matches[1]
    }
    
    # Find ScriptableObject classes - more flexible regex
    foreach ($match in [regex]::Matches($content, '(?:public|internal)\s+(?:abstract\s+)?(?:sealed\s+)?(?:partial\s+)?class\s+(\w+)\s*:\s*ScriptableObject', [System.Text.RegularExpressions.RegexOptions]::Multiline)) {
        $className = $matches[1].Value
        
        # Check for CreateAssetMenu
        $hasCreateAssetMenu = $content -match "\[CreateAssetMenu"
        
        # Get script GUID
        $scriptGuid = ""
        $metaPath = "$($script.FullName).meta"
        if (Test-Path "$($script.FullName).meta") {
            $metaContent = Get-Content "$($script.FullName).meta" -Raw
            if ($metaContent -match 'guid: ([a-f0-9]{32})') {
                $scriptGuid = $matches[1]
            }
        }
        
        # Find instances in project (.asset files that reference this script)
        $instanceCount = 0
        $instancePaths = @()
        $assetFiles = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.asset'
        foreach ($asset in $assetFiles) {
            $assetContent = Get-Content $asset.FullName -Raw -Head 500
            if ($assetContent -match "m_Script: \{fileID: \d+, guid: $([regex]::Escape($scriptGuid))") {
                $instanceCount++
                $instancePaths += $asset.FullName.Replace('C:\FFNOVA\', '')
            }
        }
        
        $notes = ""
        if ($instanceCount -eq 0) {
            $notes = "No instances found"
        }
        else {
            $notes = "$instanceCount instance(s) found"
        }
        
        $soClasses += [PSCustomObject]@{
            ClassName = $matches[1].Value
            ScriptPath = $script.FullName.Replace('C:\FFNOVA\', '')
            ScriptGUID = $scriptGuid
            Namespace = $namespace
            IsScriptableObject = "True"
            HasCreateAssetMenu = $hasCreateAssetMenu
            InstanceCount = $instanceCount
            InstancePaths = $instancePaths -join ";"
            AssetFilePaths = ($instancePaths -join ";")
            Notes = $notes
        }
    }
}

# If no classes found with : ScriptableObject, check for classes that should be
# Also scan .asset files to see what ScriptableObjects exist
$assetFiles = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.asset'
$assetCount = $assetFiles.Count
Write-Host "Found $assetCount .asset files"

# Sample some asset files to see what ScriptableObjects they reference
$sampleCount = 0
$assetScriptGuids = @{}
foreach ($asset in $assetFiles) {
    $assetContent = Get-Content $asset.FullName -Raw -Head 200
    if ($assetContent -match 'm_Script: \{fileID: \d+, guid: ([a-f0-9]{32})') {
        $assetScriptGuids += $matches[1].Value
    }
    $sampleCount++
    if ($sampleCount -ge 1000) { break }
}

$uniqueGuids = $assetScriptGuids | Select-Object -Unique
Write-Host "Found $($uniqueGuids.Count) unique script GUIDs in sampled .asset files"

# Map GUIDs to script names
$scriptGuidToName = @{}
$scripts = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs'
foreach ($script in $scripts) {
    $metaPath = "$($script.FullName).meta"
    if (Test-Path $metaPath) {
        $metaContent = Get-Content $metaPath -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $guid = $matches[1]
            $scriptGuidToName[$guid] = $script.Name
        }
    }
}

foreach ($guid in $uniqueGuids) {
    $name = $scriptGuidToName[$guid]
    if (-not $name) { $name = "UNKNOWN" }
    $lines += "`"$name`",,`"$guid`,,,,,,,`"$guid found in .asset files`""
}

# Export
$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"