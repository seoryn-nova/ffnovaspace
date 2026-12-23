# Generate MonoBehaviour Scene/Prefab Map CSV
$output = "C:\FFNOVA\Reports\FFNOVA\Phase2A\MONOBEHAVIOUR_SCENE_PREFAB_MAP.csv"

$header = "MonoBehaviourScript,ScriptPath,ScriptGUID,Namespace,ClassName,InScene,ScenePath,InPrefab,PrefabPath,ComponentCount,HasSerializeField,HasRequireComponent,IsScriptableObject,Notes"
$lines = @($header)

# Get all FFNOVA C# scripts
$scripts = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Where-Object { $_.FullName -like '*FFNOVA*' -or $_.FullName -like '*Core*' -or $_.FullName -like '*Networking*' -or $_.FullName -like '*Protocol*' -or $_.FullName -like '*Bootstrap*' }

foreach ($script in $scripts) {
    $scriptPath = $script.FullName
    $relPath = $script.FullName.Replace('C:\FFNOVA\', '')
    $content = Get-Content $script.FullName -Raw
    
    # Get script GUID from meta file
    $metaPath = "$($script.FullName).meta"
    $scriptGuid = ""
    if (Test-Path $metaPath) {
        $metaContent = Get-Content $metaPath -Raw
        if ($metaContent -match 'guid: ([a-f0-9]{32})') {
            $scriptGuid = $matches[1]
        }
    }
    
    # Extract namespace
    $namespace = ""
    if ($content -match 'namespace\s+([\w.]+)') {
        $namespace = $matches[1]
    }
    
    # Extract class names
    $classNames = @()
    foreach ($match in [regex]::Matches($content, '(public|internal)\s+class\s+(\w+)')) {
        $classNames += $matches[2]
    }
    $classNamesStr = $classNames -join ";"
    
    # Check if MonoBehaviour
    $isMono = $content -match ': MonoBehaviour'
    
    # Check if ScriptableObject
    $isSO = $content -match ': ScriptableObject'
    
    # Check for SerializeField
    $hasSerializeField = $content -match '\[SerializeField\]'
    
    # Check for RequireComponent
    $hasRequireComponent = $content -match '\[RequireComponent'
    
    # Check for Unity lifecycle methods
    $hasUpdate = $content -match 'void Update\(\)'
    $hasFixedUpdate = $content -match 'void FixedUpdate\(\)'
    $hasAwake = $content -match 'void Awake\(\)'
    $hasStart = $content -match 'void Start\(\)'
    $hasOnDestroy = $content -match 'void OnDestroy\(\)'
    
    # Count coroutines
    $coroutines = ([regex]::Matches($content, 'IEnumerator\s+\w+')).Count
    
    # Check if referenced in scenes/prefabs (we'll do a quick check)
    $inScene = "Unknown"
    $inPrefab = "Unknown"
    $scenePath = ""
    $prefabPath = ""
    $componentCount = 0
    
    # For now, mark as unknown - would need to scan all scenes/prefabs
    $line = "`"$classNamesStr`",$relPath,$scriptGuid,$namespace,$classNamesStr,$inScene,$scenePath,$inPrefab,$prefabPath,$componentCount,$hasSerializeField,$hasRequireComponent,$isSO,"
    $lines += $line
}

$lines | Set-Content -Path $output -Encoding UTF8
Write-Host "Generated: $output"