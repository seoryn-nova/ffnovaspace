# Generate Inspector Reference Readiness CSV
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\INSPECTOR_REFERENCE_READINESS.csv"

$header = "MonoBehaviourScript,FieldName,FieldType,HasSerializeField,IsPublic,IsPrivate,RequiresAssignment,DefaultValue,Notes"
$lines = @($header)

# Get all FFNOVA C# scripts
$scripts = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Where-Object { 
    $_.FullName -like '*FFNOVA*' -or $_.FullName -like '*Core*' -or $_.FullName -like '*Networking*' -or $_.FullName -like '*Protocol*' -or $_.FullName -like '*Bootstrap*' 
}

foreach ($script in $scripts) {
    $relPath = $script.FullName.Replace('C:\FFNOVA\', '')
    $content = Get-Content $script.FullName -Raw
    
    # Extract class names
    $classNames = @()
    foreach ($match in [regex]::Matches($content, '^\s*(public|internal)\s+(?:abstract\s+|sealed\s+|partial\s+)?class\s+(\w+)', [System.Text.RegularExpressions.RegexOptions]::Multiline)) {
        $classNames += $match.Groups[2].Value
    }
    
    foreach ($className in $classNames) {
        # Find fields in this class (simplified - look for fields after class declaration)
        $classPattern = "class\s+$className\s*\{([^}]+)\}"
        $classMatch = [regex]::Match($content, $classPattern, [System.Text.RegularExpressions.RegexOptions]::Singleline)
        
        if ($classMatch.Success) {
            $classContent = $classMatch.Groups[1].Value
            
            # Find fields
            $fieldMatches = [regex]::Matches($classContent, '(?:(public|private|protected|internal)\s+)?(?:\[SerializeField\]\s*)?(\w+(?:\[\])?)\s+(\w+)\s*(?:=\s*[^;]+)?;')
            
            foreach ($match in $fieldMatches) {
                $accessMod = if ($match.Groups[1].Value) { $match.Groups[1].Value } else { "private" }
                $serializeField = $match.Groups[0].Value -match '\[SerializeField\]'
                $fieldType = $match.Groups[2].Value
                $fieldName = $match.Groups[3].Value
                
                $hasSerializeField = $serializeField
                $isPublic = $accessMod -eq 'public'
                $isPrivate = $accessMod -eq 'private'
                $requiresAssignment = ($serializeField -or $isPublic) -and $isPrivate
                
                $defaultValue = ""
                if ($match.Groups[0].Value -match '=\s*([^;]+)') {
                    $defaultValue = $matches[1]
                }
                
                $notes = ""
                if ($fieldType -like "*GameObject*" -or $fieldType -like "*Transform*" -or $fieldType -like "*Component*") {
                    $notes = "Unity reference - needs Inspector assignment"
                }
                elseif ($fieldType -like "*MonoBehaviour*") {
                    $notes = "Script reference - needs Inspector assignment"
                }
                
                $lines += "`"$className`",$fieldName,$fieldType,$serializeField,$isPublic,$isPrivate,$requiresAssignment,`"$defaultValue`",`"$notes`""
            }
        }
    }
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"