# FFNOVA 1.62.2 Forensic Audit Script v2 - Fixed paths
Write-Host "=== FFNOVA 1.62.2 FORENSIC AUDIT v2 ==="
Write-Host "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Host ""

# =============================================
# 1. C# IMPLEMENTATION ANALYSIS
# =============================================
Write-Host "### 1. C# IMPLEMENTATION ANALYSIS ###"
Write-Host ""

$csFiles = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Sort-Object FullName
Write-Host "Total C# files: $($csFiles.Count)"
Write-Host ""

$auditResults = @()

foreach ($file in $csFiles) {
    $content = Get-Content $file.FullName -Raw
    $lines = $content.Split("`n")
    
    $result = [PSCustomObject]@{
        File = $file.FullName
        RelativePath = $file.FullName.Replace('C:\FFNOVA\', '')
        Lines = $lines.Count
        HasNamespace = $content -match 'namespace FFNOVA'
        ClassCount = ($content -match '^\s*(public|internal|private)\s+(class|struct|interface|enum)').Count
        
        NotImplementedThrows = ($content -match 'throw new NotImplementedException').Count
        ThrowNotImplemented = ($content -match 'throw NotImplementedException').Count
        TodoComments = ($content -match '(?i)//\s*TODO|/\*.*TODO').Count
        FixmeComments = ($content -match '(?i)//\s*FIXME|/\*.*FIXME').Count
        HackComments = ($content -match '(?i)//\s*HACK|/\*.*HACK').Count
        PlaceholderComments = ($content -match '(?i)PLACEHOLDER|STUB|MOCK|DUMMY').Count
        
        MethodCount = ($content -match '^\s*(public|internal|private|protected)\s+\w+\s+\w+\s*\(').Count
        EmptyMethods = ($content -match '^\s*(public|internal|private|protected)\s+\w+\s+\w+\s*\([^)]*\)\s*\{\s*\}').Count
        MethodsWithOnlyThrow = ($content -match '^\s*(public|internal|private|protected)\s+\w+\s+\w+\s*\([^)]*\)\s*\{\s*throw').Count
        
        MonoBehaviourCount = ($content -match ': MonoBehaviour').Count
        ScriptableObjectCount = ($content -match ': ScriptableObject').Count
        SerializeFieldCount = ($content -match '\[SerializeField\]').Count
        RequireComponentCount = ($content -match '\[RequireComponent').Count
        
        MessageIdReferences = ($content -match 'MessageId\.').Count
        ProtoMemberCount = ($content -match '\[ProtoMember').Count
        ProtoContractCount = ($content -match '\[ProtoContract\]').Count
        
        EventSubscriptions = ($content -match '\+\=').Count
        EventDeclarations = ($content -match 'event Action').Count
        
        CoroutineCount = ($content -match 'IEnumerator|StartCoroutine').Count
        
        UpdateMethods = ($content -match 'void Update\(\)').Count
        FixedUpdateMethods = ($content -match 'void FixedUpdate\(\)').Count
        LateUpdateMethods = ($content -match 'void LateUpdate\(\)').Count
        AwakeMethods = ($content -match 'void Awake\(\)').Count
        StartMethods = ($content -match 'void Start\(\)').Count
        OnDestroyMethods = ($content -match 'void OnDestroy\(\)').Count
        
        # Specific gameplay implementations
        HasVector3 = $content -match 'Vector3'
        HasQuaternion = $content -match 'Quaternion'
        HasRaycast = $content -match 'Physics\.Raycast|RaycastHit'
        HasCoroutine = $content -match 'IEnumerator|yield return'
        HasAsync = $content -match 'async|await|Task\<'
        HasDictionary = $content -match 'Dictionary\<'
        HasList = $content -match 'List\<'
        HasLinq = $content -match 'System\.Linq|Where\(|Select\(|FirstOrDefault'
    }
    
    $auditResults += $result
}

# Summary
Write-Host "## Summary Statistics:"
Write-Host "  Total Lines: $($auditResults | Measure-Object -Property Lines -Sum | Select -ExpandProperty Sum)"
Write-Host "  Total Classes/Structs: $($auditResults | Measure-Object -Property ClassCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  Total Methods: $($auditResults | Measure-Object -Property MethodCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  Empty Methods: $($auditResults | Measure-Object -Property EmptyMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Methods with only throw: $($auditResults | Measure-Object -Property MethodsWithOnlyThrow -Sum | Select -ExpandProperty Sum)"
Write-Host "  NotImplementedException throws: $($auditResults | Measure-Object -Property NotImplementedThrows -Sum | Select -ExpandProperty Sum)"
Write-Host "  TODO comments: $($auditResults | Measure-Object -Property TodoComments -Sum | Select -ExpandProperty Sum)"
Write-Host "  Placeholder/Stub comments: $($auditResults | Measure-Object -Property PlaceholderComments -Sum | Select -ExpandProperty Sum)"
Write-Host ""
Write-Host "  MonoBehaviours: $($auditResults | Measure-Object -Property MonoBehaviourCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  ScriptableObjects: $($auditResults | Measure-Object -Property ScriptableObjectCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  [SerializeField]: $($auditResults | Measure-Object -Property SerializeFieldCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  [RequireComponent]: $($auditResults | Measure-Object -Property RequireComponentCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  Update methods: $($auditResults | Measure-Object -Property UpdateMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  FixedUpdate methods: $($auditResults | Measure-Object -Property FixedUpdateMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Coroutines: $($auditResults | Measure-Object -Property CoroutineCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  Async/Await: $($auditResults | Where-Object { $_.HasAsync } | Measure-Object | Select -ExpandProperty Count)"
Write-Host "  Raycast usage: $($auditResults | Where-Object { $_.HasRaycast } | Measure-Object | Select -ExpandProperty Count)"
Write-Host ""
Write-Host "  ProtoContract: $($auditResults | Measure-Object -Property ProtoContractCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  ProtoMember: $($auditResults | Measure-Object -Property ProtoMemberCount -Sum | Select -ExpandProperty Sum)"
Write-Host "  MessageId refs: $($auditResults | Measure-Object -Property MessageIdReferences -Sum | Select -ExpandProperty Sum)"
Write-Host ""

# Per-file detail
Write-Host "## Per-File Detail:"
Write-Host ""
$auditResults | Format-Table RelativePath, Lines, ClassCount, MethodCount, EmptyMethods, MethodsWithOnlyThrow, NotImplementedThrows, TodoComments, PlaceholderComments, MonoBehaviourCount, SerializeFieldCount, RequireComponentCount, UpdateMethods, FixedUpdateMethods, CoroutineCount, HasAsync, HasRaycast -AutoSize
Write-Host ""

# Export to CSV
$auditResults | Export-Csv -Path 'C:\FFNOVA\Reports\FFNOVA\CSharp_Implementation_Audit.csv' -NoTypeInformation
Write-Host "Exported: C:\FFNOVA\Reports\FFNOVA\CSharp_Implementation_Audit.csv"
Write-Host ""

# =============================================
# 2. GHIDRA ANALYSIS STATUS
# =============================================
Write-Host "### 2. GHIDRA ANALYSIS STATUS ###"
Write-Host ""

$ghidraDb = Get-Item 'C:\FFNOVA\Ghidra_Projects\FFNOVA_1.62.2\FFNOVA_1.62.2.rep\idata\00\~00000001.db\db.1.gbf'
if ($ghidraDb) {
    Write-Host "Ghidra Database: $([math]::Round($ghidraDb.Length / 1MB, 1)) MB"
    Write-Host "  Path: $($ghidraDb.FullName)"
    Write-Host "  Last Modified: $($ghidraDb.LastWriteTime)"
}

$importLog = Get-Item 'C:\FFNOVA\Ghidra_Projects\FFNOVA_1.62.2\import.log'
if ($importLog) {
    $logContent = Get-Content $importLog -Raw
    Write-Host ""
    Write-Host "Import Log Summary:"
    if ($logContent -match 'Total Time\s+(\d+)') {
        Write-Host "  Total Analysis Time: $($matches[1]) seconds"
    }
    if ($logContent -match 'Create Function\s+([\d.]+)') {
        Write-Host "  Functions Created: $($matches[1])"
    }
    if ($logContent -match 'Disassemble\s+([\d.]+)') {
        Write-Host "  Disassembly Time: $($matches[1]) seconds"
    }
    if ($logContent -match 'Function Start Search\s+([\d.]+)') {
        Write-Host "  Function Start Search: $($matches[1]) seconds"
    }
    if ($logContent -match 'Decompiler Switch Analysis\s+([\d.]+)') {
        Write-Host "  Decompiler Analysis: $($matches[1]) seconds"
    }
    if ($logContent -match 'Analysis timed out') {
        Write-Host "  STATUS: ANALYSIS TIMED OUT (incomplete)"
    }
}

$importErr = Get-Item 'C:\FFNOVA\Ghidra_Projects\FFNOVA_1.62.2\import_err.log'
if ($importErr) {
    $errContent = Get-Content $importErr -Raw
    Write-Host ""
    Write-Host "Import Errors:"
    Write-Host "  $errContent"
}

# Check for exported artifacts
$outputDir = 'C:\FFNOVA\Il2CppDumper_Output'
if (Test-Path $outputDir) {
    Write-Host ""
    Write-Host "Il2CppDumper Output:"
    Get-ChildItem $outputDir -Recurse -File | ForEach-Object {
        Write-Host "  $($_.Name): $([math]::Round($_.Length / 1KB, 1)) KB"
    }
}

Write-Host ""

# =============================================
# 3. GO BACKEND ANALYSIS
# =============================================
Write-Host "### 3. GO BACKEND ANALYSIS ###"
Write-Host ""

$goFiles = Get-ChildItem 'C:\FFNOVA\Backend\Server' -Recurse -Filter '*.go' | Sort-Object FullName
Write-Host "Total Go files: $($goFiles.Count)"
Write-Host ""

$goAudit = @()

foreach ($file in $goFiles) {
    $content = Get-Content $file.FullName -Raw
    $lines = $content.Split("`n")
    
    $result = [PSCustomObject]@{
        File = $file.FullName
        RelativePath = $file.FullName.Replace('C:\FFNOVA\Backend\Server\', '')
        Lines = $lines.Count
        FuncCount = ($content -match '^\s*func\s+\w+\s*\(').Count
        StructCount = ($content -match '^\s*type\s+\w+\s+struct').Count
        InterfaceCount = ($content -match '^\s*type\s+\w+\s+interface').Count
        TodoComments = ($content -match '(?i)//\s*TODO|/\*.*TODO').Count
        ErrorHandling = ($content -match 'if err != nil').Count
        LogStatements = ($content -match 'log\.').Count
        
        ProtoUnmarshal = ($content -match 'proto\.Unmarshal').Count
        ProtoMarshal = ($content -match 'proto\.Marshal').Count
        SqlQueries = ($content -match '(?i)SELECT|INSERT|UPDATE|DELETE').Count
        TxOperations = ($content -match '\.BeginTxx|\.Commit\(\)|\.Rollback\(\)').Count
        
        HandleMessage = ($content -match 'HandleMessage').Count
        SwitchCases = ($content -match 'case protocol\.MessageId_').Count
    }
    
    $goAudit += $result
}

$goAudit | Format-Table RelativePath, Lines, FuncCount, StructCount, InterfaceCount, TodoComments, ErrorHandling, LogStatements, ProtoUnmarshal, ProtoMarshal, SqlQueries, TxOperations, HandleMessage, SwitchCases -AutoSize
Write-Host ""

# =============================================
# 4. PROTOCOL COMPATIBILITY
# =============================================
Write-Host "### 4. PROTOCOL COMPATIBILITY ###"
Write-Host ""

$csharpProto = Get-Content 'C:\FFNOVA\Assets\Scripts\Protocol\Messages.cs' -Raw
$goProto = Get-Content 'C:\FFNOVA\Backend\protocol\messages.proto' -Raw

$csharpIds = [regex]::Matches($csharpProto, 'MessageId_\w+\s*=\s*(\d+)') | ForEach-Object { $_.Groups[1].Value }
Write-Host "C# Message IDs found: $($csharpIds.Count)"
$csharpIds | ForEach-Object { Write-Host "  $_" }

$goIds = [regex]::Matches($goProto, 'message\s+(\w+)') | ForEach-Object { $_.Groups[1].Value }
Write-Host "Go Protobuf Messages: $($goIds.Count)"

$goMsgIds = Get-Content 'C:\FFNOVA\Backend\protocol\messageid.go' -Raw
$goMsgIdValues = [regex]::Matches($goMsgIds, 'MessageId_\w+\s*MessageId\s*=\s*(\d+)') | ForEach-Object { $_.Groups[1].Value }
Write-Host "Go MessageId constants: $($goMsgIdValues.Count)"

$protoMembers = [regex]::Matches($csharpProto, '\[ProtoMember\((\d+)\)\]') | ForEach-Object { [int]$_.Groups[1].Value } | Sort-Object | Get-Unique
Write-Host "C# ProtoMember numbers used: $($protoMembers.Count) unique values"

$protoFields = [regex]::Matches($goProto, '=\s*(\d+)\s*;') | ForEach-Object { [int]$_.Groups[1].Value } | Sort-Object | Get-Unique
Write-Host "Go proto field numbers: $($protoFields.Count) unique values"

# Cross-check message IDs
Write-Host ""
Write-Host "Message ID Cross-Reference:"
$csharpMsgNames = [regex]::Matches($csharpProto, '(MessageId_\w+)\s*=\s*(\d+)') | ForEach-Object { @{ Name=$_.Groups[1].Value; Id=$_.Groups[2].Value } }
$goMsgNames = [regex]::Matches($goMsgIds, '(MessageId_\w+)\s*MessageId\s*=\s*(\d+)') | ForEach-Object { @{ Name=$_.Groups[1].Value; Id=$_.Groups[2].Value } }

foreach ($cs in $csharpMsgNames) {
    $match = $goMsgNames | Where-Object { $_.Name -eq $cs.Name }
    if ($match) {
        if ($match.Id -eq $cs.Id) {
            Write-Host "  ✅ $($cs.Name) = $($cs.Id) (MATCH)"
        } else {
            Write-Host "  ❌ $($cs.Name): C#=$($cs.Id) vs Go=$($match.Id) (MISMATCH)"
        }
    } else {
        Write-Host "  ⚠️  $($cs.Name) = $($cs.Id) (MISSING IN GO)"
    }
}

Write-Host ""

# =============================================
# 5. UNITY SCENES & PREFABS
# =============================================
Write-Host "### 5. UNITY SCENES & PREFABS ###"
Write-Host ""

$scenes = Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.unity'
Write-Host "Scene files (.unity): $($scenes.Count)"

$prefabs = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.prefab'
Write-Host "Prefab files (.prefab): $($prefabs.Count)"

$sceneMetas = Get-ChildItem 'C:\FFNOVA\Assets\Scenes' -Recurse -Filter '*.meta'
Write-Host "Scene .meta files: $($sceneMetas.Count)"

# Sample scene analysis
Write-Host ""
Write-Host "Sample scene analysis (first 5 scenes):"
$sceneSample = $scenes | Select-Object -First 5
foreach ($scene in $sceneSample) {
    $content = Get-Content $scene.FullName -Raw
    $lineCount = $content.Split("`n").Count
    $gameObjects = ($content -match '^--- !u!1').Count
    $monoBehaviours = ($content -match '^--- !u!114').Count
    Write-Host "  $($scene.Name): $lineCount lines, $gameObjects GameObjects, $monoBehaviours MonoBehaviours"
}

Write-Host ""

# =============================================
# 6. MONOBEHAVIOUR ATTACHMENT STATUS
# =============================================
Write-Host "### 6. MONOBEHAVIOUR ATTACHMENT STATUS ###"
Write-Host ""

$monoScripts = $auditResults | Where-Object { $_.MonoBehaviourCount -gt 0 }
Write-Host "C# files with MonoBehaviour: $($monoScripts.Count)"
foreach ($ms in $monoScripts) {
    Write-Host "  $($ms.RelativePath): $($ms.MonoBehaviourCount) MonoBehaviour(s), $($ms.UpdateMethods) Update, $($ms.FixedUpdateMethods) FixedUpdate, $($ms.CoroutineCount) Coroutines"
}

$requireComp = $auditResults | Where-Object { $_.RequireComponentCount -gt 0 }
Write-Host ""
Write-Host "Files with [RequireComponent]: $($requireComp.Count)"
foreach ($rc in $requireComp) {
    Write-Host "  $($rc.RelativePath): $($rc.RequireComponentCount) attributes"
}

Write-Host ""

# =============================================
# 7. SCRIPTABLEOBJECT & ASSET STATUS
# =============================================
Write-Host "### 7. SCRIPTABLEOBJECT & ASSET STATUS ###"
Write-Host ""

$soScripts = $auditResults | Where-Object { $_.ScriptableObjectCount -gt 0 }
Write-Host "C# files with ScriptableObject: $($soScripts.Count)"
foreach ($so in $soScripts) {
    Write-Host "  $($so.RelativePath): $($so.ScriptableObjectCount) ScriptableObject(s)"
}

$resources = Get-ChildItem 'C:\FFNOVA\Assets\Resources' -Recurse -File
Write-Host ""
Write-Host "Resources folder files: $($resources.Count)"
$resources | Group-Object Extension | ForEach-Object { Write-Host "  $($_.Name): $($_.Count) files" }

# Check for .asset files (ScriptableObject instances)
$assetFiles = Get-ChildItem 'C:\FFNOVA\Assets' -Recurse -Filter '*.asset'
Write-Host ""
Write-Host ".asset files (ScriptableObject instances): $($assetFiles.Count)"
$assetFiles | Group-Object { $_.Directory.Name } | ForEach-Object { Write-Host "  $($_.Name): $($_.Count) files" }

Write-Host ""

# =============================================
# 8. COMPILATION & TEST RESULTS
# =============================================
Write-Host "### 8. COMPILATION & TEST RESULTS ###"
Write-Host ""

Write-Host "Go Backend Build Test:"
$buildResult = & cd 'C:\FFNOVA\Backend\Server'; go build -o ffnova-server-test.exe . 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✅ Go build: SUCCESS"
    Remove-Item 'C:\FFNOVA\Backend\Server\ffnova-server-test.exe' -ErrorAction SilentlyContinue
} else {
    Write-Host "  ❌ Go build: FAILED"
    Write-Host "  $buildResult"
}

Write-Host ""
Write-Host "C# Syntax Check (namespace validation):"
$csNamespaceErrors = $auditResults | Where-Object { -not $_.HasNamespace }
Write-Host "  Files without FFNOVA namespace: $($csNamespaceErrors.Count)"

$csproj = Get-Item 'C:\FFNOVA\Assembly-CSharp.csproj'
if ($csproj) {
    $csprojContent = Get-Content $csproj.FullName -Raw
    $compileItems = [regex]::Matches($csprojContent, '<Compile Include="([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
    Write-Host "  CSProj Compile items: $($compileItems.Count)"
    $missingFromCsproj = $csFiles | Where-Object { 
        $relPath = $_.FullName.Replace('C:\FFNOVA\', '').Replace('/', '\')
        $compileItems -notcontains $relPath 
    } | Select-Object -First 20
    if ($missingFromCsproj.Count -gt 0) {
        Write-Host "  Files in Assets/Scripts but NOT in csproj:"
        $missingFromCsproj | ForEach-Object { Write-Host "    $($_.FullName.Replace('C:\FFNOVA\', ''))" }
    }
}

Write-Host ""

# =============================================
# 9. NETWORKING & GAMEPLAY TESTS
# =============================================
Write-Host "### 9. NETWORKING & GAMEPLAY TEST STATUS ###"
Write-Host ""

$testFiles = Get-ChildItem 'C:\FFNOVA' -Recurse -Filter '*Test*.cs' -ErrorAction SilentlyContinue
Write-Host "C# Test files found: $($testFiles.Count)"

$goTestFiles = Get-ChildItem 'C:\FFNOVA\Backend' -Recurse -Filter '*_test.go' -ErrorAction SilentlyContinue
Write-Host "Go Test files found: $($goTestFiles.Count)"

$integrationFiles = Get-ChildItem 'C:\FFNOVA' -Recurse -Filter '*Integration*.cs' -ErrorAction SilentlyContinue
Write-Host "Integration test files: $($integrationFiles.Count)"

Write-Host ""

# =============================================
# 10. ANDROID BUILD READINESS
# =============================================
Write-Host "### 10. ANDROID BUILD READINESS ###"
Write-Host ""

$gradleFiles = Get-ChildItem 'C:\FFNOVA' -Recurse -Filter '*.gradle' -ErrorAction SilentlyContinue
Write-Host "Gradle files: $($gradleFiles.Count)"

$manifestFiles = Get-ChildItem 'C:\FFNOVA' -Recurse -Filter 'AndroidManifest.xml' -ErrorAction SilentlyContinue
Write-Host "AndroidManifest.xml files: $($manifestFiles.Count)"

$keystoreFiles = Get-ChildItem 'C:\FFNOVA' -Recurse -Filter '*.keystore' -ErrorAction SilentlyContinue
Write-Host "Keystore files: $($keystoreFiles.Count)"

$projectSettings = Get-ChildItem 'C:\FFNOVA\ProjectSettings' -Filter '*.asset'
Write-Host "ProjectSettings files: $($projectSettings.Count)"

$unityVersion = Get-Content 'C:\FFNOVA\ProjectSettings\ProjectVersion.txt' -Raw
Write-Host "Unity Version: $unityVersion"

# Check for IL2CPP settings
$editorSettings = Get-Content 'C:\FFNOVA\ProjectSettings\EditorSettings.asset' -Raw
if ($editorSettings -match 'scriptingBackend') {
    Write-Host "Scripting Backend configured"
}

Write-Host ""
Write-Host "=== AUDIT COMPLETE ==="