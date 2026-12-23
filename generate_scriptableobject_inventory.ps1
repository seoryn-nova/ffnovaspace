# Generate ScriptableObject Inventory CSV
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\SCRIPTABLEOBJECT_INVENTORY.csv"

$header = "ClassName,ScriptPath,ScriptGUID,Namespace,IsScriptableObject,HasCreateAssetMenu,InstanceCount,InstancePaths,Notes"
$lines = @($header)

# Find all ScriptableObject classes in C# files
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
    foreach ($match in [regex]::Matches($content, '^\s*(public|internal)\s+(?:abstract\s+|sealed\s+|partial\s+)?class\s+(\w+)\s*:\s*ScriptableObject', [System.Text.RegularExpressions.RegexOptions]::Multiline)) {
        $className = $matches[2].Value
        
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
            $assetContent = Get-Content $asset.FullName -Raw -Head 500
            if ($assetContent -match "m_Script: \{fileID: \d+, guid: $([regex]::Escape($scriptGuid))") {
                $instanceCount++
                $instancePaths += $asset.FullName.Replace('C:\FFNOVA\', '')
            }
        }
        
        $notes = ""
        if ($instanceCount -eq 0 -and $match.Groups[1].Value -match 'CreateAssetMenu') {
            $notes = "Has CreateAssetMenu but no instances found"
        }
        elseif ($instanceCount -gt 0) {
            $notes = "$instanceCount instance(s) found"
        }
        else {
            $notes = "No instances found"
        }
        
        $soClasses += [PSCustomObject]@{
            ClassName = $matches[2].Value
            ScriptPath = $script.FullName.Replace('C:\FFNOVA\', '')
            ScriptGUID = $scriptGuid
            Namespace = $namespace
            IsScriptableObject = "True"
            HasCreateAssetMenu = $hasCreateAssetMenu
            InstanceCount = $instanceCount
            InstancePaths = $instancePaths -join ";"
            Notes = $notes
        }
    }
    
    # Also check for classes that should be ScriptableObject but aren't
    # (classes with data that should be serialized)
}

# Find existing .asset files that might be ScriptableObject instances
$assetFiles = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.asset'
$assetCount = $assetFiles.Count
Write-Host "Found $assetCount .asset files"

# Export
$soClasses | Export-Csv -Path $output -NoTypeInformation -Encoding UTF8
Write-Host "Generated: $output with $($soClasses.Count) ScriptableObject classes"