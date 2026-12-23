# Generate ScriptableObject Inventory CSV - Simple Version
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\SCRIPTABLEOBJECT_INVENTORY.csv"

$header = "ClassName,ScriptPath,ScriptGUID,Namespace,IsScriptableObject,HasCreateAssetMenu,InstanceCount,InstancePaths,AssetFilePaths,Notes"
$lines = @($header)

# Check for ScriptableObject classes in FFNOVA scripts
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
    
    # Find ScriptableObject classes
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
        
        # Find instances in project (.asset files)
        $instanceCount = 0
        $instancePaths = @()
        $assetFiles = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.asset'
        foreach ($asset in $assetFiles) {
            $assetContent = Get-Content $asset.FullName -Raw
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

# If no ScriptableObject classes found in FFNOVA scripts, note that
if ($soClasses.Count -eq 0) {
    $lines = @($header)
    $lines += "NO_SCRIPTABLEOBJECT_CLASSES_FOUND,,,,,,,,,No ScriptableObject classes found in FFNOVA scripts. All data appears to be in .bytes config files or MonoBehaviour components."
    $lines | Set-Content -Path $output -Encoding UTF8
    Write-Host "Generated: $output (no ScriptableObject classes found)"
    exit
}

# Export
$soClasses | Export-Csv -Path $output -NoTypeInformation -Encoding UTF8
Write-Host "Generated: $output with $($soClasses.Count) ScriptableObject classes"