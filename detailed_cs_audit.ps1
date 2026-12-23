# Detailed C# Implementation Audit - Accurate counting
Write-Host "=== DETAILED C# AUDIT ==="
Write-Host ""

$csFiles = Get-ChildItem 'C:\FFNOVA\Assets\Scripts' -Recurse -Filter '*.cs' | Sort-Object FullName

$results = @()

foreach ($file in $csFiles) {
    $content = Get-Content $file.FullName -Raw
    $lines = $content.Split("`n")
    
    # Count actual methods (with bodies)
    $methodPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{'
    $methods = [regex]::Matches($content, $methodPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count empty methods
    $emptyPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{\s*\}'
    $emptyMethods = [regex]::Matches($content, $emptyPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count methods with only throw
    $throwPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{\s*throw'
    $throwMethods = [regex]::Matches($content, $throwPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count NotImplementedException
    $notImpl = ($content -split 'NotImplementedException').Count - 1
    
    # Count TODO/FIXME
    $todos = ($content -split '(?i)//\s*TODO|/\*.*TODO').Count - 1
    $fixmes = ($content -split '(?i)//\s*FIXME|/\*.*FIXME').Count - 1
    
    # Count actual class/struct/interface/enum definitions
    $classDefs = [regex]::Matches($content, '^\s*(public|internal|private)\s+(class|struct|interface|enum)\s+\w+', [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count [SerializeField]
    $serializeFields = [regex]::Matches($content, '\[SerializeField\]')
    
    # Count [RequireComponent]
    $requireComps = [regex]::Matches($content, '\[RequireComponent')
    
    # Count ProtoMember
    $protoMembers = [regex]::Matches($content, '\[ProtoMember')
    
    # Count ProtoContract
    $protoContracts = [regex]::Matches($content, '\[ProtoContract\]')
    
    # Count MessageId references
    $msgIds = [regex]::Matches($content, 'MessageId\.')
    
    # Count event declarations
    $events = [regex]::Matches($content, 'event Action')
    
    # Count coroutines (IEnumerator + yield return)
    $coroutines = [regex]::Matches($content, 'IEnumerator\s+\w+')
    $yieldReturns = [regex]::Matches($content, 'yield return')
    
    # Count async/await
    $asyncMethods = [regex]::Matches($content, 'async\s+(static\s+)?\w+\s+\w+\s*\(')
    $awaits = [regex]::Matches($content, 'await\s+')
    
    # Count Update/FixedUpdate/LateUpdate/Awake/Start/OnDestroy
    $updates = [regex]::Matches($content, 'void Update\(\)')
    $fixedUpdates = [regex]::Matches($content, 'void FixedUpdate\(\)')
    $lateUpdates = [regex]::Matches($content, 'void LateUpdate\(\)')
    $awakes = [regex]::Matches($content, 'void Awake\(\)')
    $starts = [regex]::Matches($content, 'void Start\(\)')
    $onDestroys = [regex]::Matches($content, 'void OnDestroy\(\)')
    
    # Check if MonoBehaviour
    $isMono = $content -match ': MonoBehaviour'
    
    # Check if ScriptableObject
    $isSO = $content -match ': ScriptableObject'
    
    # Check for Raycast
    $raycasts = [regex]::Matches($content, 'Physics\.Raycast|RaycastHit')
    
    $result = [PSCustomObject]@{
        File = $file.Name
        Lines = $lines.Count
        Classes = $classDefs.Count
        Methods = $methods.Count
        EmptyMethods = $emptyMethods.Count
        ThrowOnlyMethods = $throwMethods.Count
        NotImplException = $notImpl
        TODOs = $todos
        FIXMEs = $fixmes
        SerializeFields = $serializeFields.Count
        RequireComponents = $requireComps.Count
        ProtoMembers = $protoMembers.Count
        ProtoContracts = $protoContracts.Count
        MessageIdRefs = $msgIds.Count
        Events = $events.Count
        Coroutines = $coroutines.Count
        YieldReturns = $yieldReturns.Count
        AsyncMethods = $asyncMethods.Count
        Awaits = $awaits.Count
        Updates = $updates.Count
        FixedUpdates = $fixedUpdates.Count
        LateUpdates = $lateUpdates.Count
        Awakes = $awakes.Count
        Starts = $starts.Count
        OnDestroys = $onDestroys.Count
        IsMonoBehaviour = $isMono
        IsScriptableObject = $isSO
        Raycasts = $raycasts.Count
    }
    
    $results += $result
}

Write-Host "## ACCURATE SUMMARY:"
Write-Host "  Total Lines: $($results | Measure-Object -Property Lines -Sum | Select -ExpandProperty Sum)"
Write-Host "  Total Classes: $($results | Measure-Object -Property Classes -Sum | Select -ExpandProperty Sum)"
Write-Host "  Total Methods: $($results | Measure-Object -Property Methods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Empty Methods: $($results | Measure-Object -Property EmptyMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Throw-Only Methods: $($results | Measure-Object -Property ThrowOnlyMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  NotImplementedException: $($results | Measure-Object -Property NotImplException -Sum | Select -ExpandProperty Sum)"
Write-Host "  TODOs: $($results | Measure-Object -Property TODOs -Sum | Select -ExpandProperty Sum)"
Write-Host "  FIXMEs: $($results | Measure-Object -Property FIXMEs -Sum | Select -ExpandProperty Sum)"
Write-Host "  [SerializeField]: $($results | Measure-Object -Property SerializeFields -Sum | Select -ExpandProperty Sum)"
Write-Host "  [RequireComponent]: $($results | Measure-Object -Property RequireComponents -Sum | Select -ExpandProperty Sum)"
Write-Host "  ProtoMembers: $($results | Measure-Object -Property ProtoMembers -Sum | Select -ExpandProperty Sum)"
Write-Host "  ProtoContracts: $($results | Measure-Object -Property ProtoContracts -Sum | Select -ExpandProperty Sum)"
Write-Host "  MessageId Refs: $($results | Measure-Object -Property MessageIdRefs -Sum | Select -ExpandProperty Sum)"
Write-Host "  Events: $($results | Measure-Object -Property Events -Sum | Select -ExpandProperty Sum)"
Write-Host "  Coroutines: $($results | Measure-Object -Property Coroutines -Sum | Select -ExpandProperty Sum)"
Write-Host "  Async Methods: $($results | Measure-Object -Property AsyncMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Updates: $($results | Measure-Object -Property Updates -Sum | Select -ExpandProperty Sum)"
Write-Host "  FixedUpdates: $($results | Measure-Object -Property FixedUpdates -Sum | Select -ExpandProperty Sum)"
Write-Host "  Raycasts: $($results | Measure-Object -Property Raycasts -Sum | Select -ExpandProperty Sum)"
Write-Host "  MonoBehaviours: $($results | Where-Object { $_.IsMonoBehaviour } | Measure-Object | Select -ExpandProperty Count)"
Write-Host "  ScriptableObjects: $($results | Where-Object { $_.IsScriptableObject } | Measure-Object | Select -ExpandProperty Count)"
Write-Host ""

Write-Host "## PER-FILE DETAIL:"
$results | Format-Table File, Lines, Classes, Methods, EmptyMethods, ThrowOnlyMethods, NotImplException, TODOs, FIXMEs, SerializeFields, RequireComponents, ProtoMembers, ProtoContracts, MessageIdRefs, Events, Coroutines, AsyncMethods, Updates, FixedUpdates, IsMonoBehaviour, IsScriptableObject, Raycasts -AutoSize

$results | Export-Csv -Path 'C:\FFNOVA\Reports\FFNOVA\CSharp_Detailed_Audit.csv' -NoTypeInformation
Write-Host ""
Write-Host "Exported to CSharp_Detailed_Audit.csv"