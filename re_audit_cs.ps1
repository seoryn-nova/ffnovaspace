# Re-audit all 29 C# files against actual source
Write-Host "=== RE-AUDITING 29 C# FILES ==="
Write-Host ""

$files = @(
    "Assets\Scripts\Core\AvatarManager.cs",
    "Assets\Scripts\Core\GameBootstrap.cs",
    "Assets\Scripts\Core\GameFacade.cs",
    "Assets\Scripts\Core\InventoryManager.cs",
    "Assets\Scripts\Core\LobbyManager.cs",
    "Assets\Scripts\Core\MatchManager.cs",
    "Assets\Scripts\Core\PlayerManager.cs",
    "Assets\Scripts\Core\SettingsManager.cs",
    "Assets\Scripts\FFNOVA\AI\BotController.cs",
    "Assets\Scripts\FFNOVA\Bootstrap\GameInitializer.cs",
    "Assets\Scripts\FFNOVA\Core\IInteractable.cs",
    "Assets\Scripts\FFNOVA\GameModes\ArmsRaceMode.cs",
    "Assets\Scripts\FFNOVA\GameModes\BattleRoyaleMode.cs",
    "Assets\Scripts\FFNOVA\GameModes\ControlMode.cs",
    "Assets\Scripts\FFNOVA\GameModes\GameModeBase.cs",
    "Assets\Scripts\FFNOVA\GameModes\GameModeManager.cs",
    "Assets\Scripts\FFNOVA\GameModes\SpawnPoints.cs",
    "Assets\Scripts\FFNOVA\GameModes\TeamDeathmatchMode.cs",
    "Assets\Scripts\FFNOVA\Input\MobileInputManager.cs",
    "Assets\Scripts\FFNOVA\Movement\CharacterMotor.cs",
    "Assets\Scripts\FFNOVA\Vehicles\VehicleController.cs",
    "Assets\Scripts\FFNOVA\Vehicles\VehiclePhysics.cs",
    "Assets\Scripts\FFNOVA\Weapons\WeaponController.cs",
    "Assets\Scripts\FFNOVA\Weapons\WeaponSystem.cs",
    "Assets\Scripts\Networking\NetworkService.cs",
    "Assets\Scripts\Networking\Protocol\ProtocolSerializer.cs",
    "Assets\Scripts\Networking\Transport\INetworkTransport.cs",
    "Assets\Scripts\Networking\Transport\TcpNetworkTransport.cs",
    "Assets\Scripts\Protocol\Messages.cs"
)

$results = @()

foreach ($relPath in $files) {
    $fullPath = "C:\FFNOVA\$relPath"
    if (-not (Test-Path $fullPath)) {
        Write-Host "MISSING: $relPath"
        continue
    }
    
    $content = Get-Content $fullPath -Raw
    $lines = $content.Split([Environment]::NewLine)
    
    # Count classes/structs/interfaces/enums
    $classDefs = [regex]::Matches($content, '^\s*(public|internal|private)\s+(class|struct|interface|enum)\s+\w+', [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count methods with bodies
    $methodPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{'
    $methods = [regex]::Matches($content, $methodPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count empty methods
    $emptyPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{\s*\}'
    $emptyMethods = [regex]::Matches($content, $emptyPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # Count methods with only throw
    $throwPattern = '^\s*(public|internal|private|protected)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)\s*\{\s*throw'
    $throwMethods = [regex]::Matches($content, $throwPattern, [System.Text.RegularExpressions.RegexOptions]::Multiline)
    
    # NotImplementedException
    $notImpl = ($content -split 'NotImplementedException').Count - 1
    
    # TODO/FIXME/HACK
    $todos = [regex]::Matches($content, '(?i)//\s*TODO|/\*.*TODO').Count
    $fixmes = [regex]::Matches($content, '(?i)//\s*FIXME|/\*.*FIXME').Count
    $hacks = [regex]::Matches($content, '(?i)//\s*HACK|/\*.*HACK').Count
    
    # Serialized fields
    $serializeFields = [regex]::Matches($content, '\[SerializeField\]').Count
    
    # RequireComponent
    $requireComps = [regex]::Matches($content, '\[RequireComponent').Count
    
    # ProtoMember
    $protoMembers = [regex]::Matches($content, '\[ProtoMember').Count
    
    # ProtoContract
    $protoContracts = [regex]::Matches($content, '\[ProtoContract\]').Count
    
    # MessageId references
    $msgIds = [regex]::Matches($content, 'MessageId\.').Count
    
    # Event declarations
    $eventDecls = [regex]::Matches($content, 'event Action').Count
    
    # Event subscriptions
    $eventSubs = [regex]::Matches($content, '\+=').Count
    
    # Coroutines (IEnumerator + yield return)
    $coroutines = [regex]::Matches($content, 'IEnumerator\s+\w+').Count
    $yieldReturns = [regex]::Matches($content, 'yield return').Count
    
    # Async/await
    $asyncMethods = [regex]::Matches($content, 'async\s+(static\s+)?\w+\s+\w+\s*\(').Count
    $awaits = [regex]::Matches($content, 'await\s+').Count
    
    # Unity lifecycle
    $updates = [regex]::Matches($content, 'void Update\(\)').Count
    $fixedUpdates = [regex]::Matches($content, 'void FixedUpdate\(\)').Count
    $lateUpdates = [regex]::Matches($content, 'void LateUpdate\(\)').Count
    $awakes = [regex]::Matches($content, 'void Awake\(\)').Count
    $starts = [regex]::Matches($content, 'void Start\(\)').Count
    $onDestroys = [regex]::Matches($content, 'void OnDestroy\(\)').Count
    
    # MonoBehaviour check
    $isMono = $content -match ': MonoBehaviour'
    
    # ScriptableObject check
    $isSO = $content -match ': ScriptableObject'
    
    # Raycast
    $raycasts = [regex]::Matches($content, 'Physics\.Raycast|RaycastHit').Count
    
    $result = [PSCustomObject]@{
        File = $relPath
        Lines = $lines.Count
        Classes = $classDefs.Count
        Methods = $methods.Count
        EmptyMethods = $emptyMethods.Count
        ThrowOnlyMethods = $throwMethods.Count
        NotImplException = $notImpl
        TODOs = $todos
        FIXMEs = $fixmes
        HACKs = $hacks
        SerializeFields = $serializeFields.Count
        RequireComponents = $requireComps.Count
        ProtoMembers = $protoMembers.Count
        ProtoContracts = $protoContracts.Count
        MessageIdRefs = $msgIds.Count
        EventDecls = $eventDecls.Count
        EventSubs = $eventSubs.Count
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
Write-Host "  HACKs: $($results | Measure-Object -Property HACKs -Sum | Select -ExpandProperty Sum)"
Write-Host "  [SerializeField]: $($results | Measure-Object -Property SerializeFields -Sum | Select -ExpandProperty Sum)"
Write-Host "  [RequireComponent]: $($results | Measure-Object -Property RequireComponents -Sum | Select -ExpandProperty Sum)"
Write-Host "  ProtoMembers: $($results | Measure-Object -Property ProtoMembers -Sum | Select -ExpandProperty Sum)"
Write-Host "  ProtoContracts: $($results | Measure-Object -Property ProtoContracts -Sum | Select -ExpandProperty Sum)"
Write-Host "  MessageId Refs: $($results | Measure-Object -Property MessageIdRefs -Sum | Select -ExpandProperty Sum)"
Write-Host "  EventDecls: $($results | Measure-Object -Property EventDecls -Sum | Select -ExpandProperty Sum)"
Write-Host "  EventSubs: $($results | Measure-Object -Property EventSubs -Sum | Select -ExpandProperty Sum)"
Write-Host "  Coroutines: $($results | Measure-Object -Property Coroutines -Sum | Select -ExpandProperty Sum)"
Write-Host "  YieldReturns: $($results | Measure-Object -Property YieldReturns -Sum | Select -ExpandProperty Sum)"
Write-Host "  AsyncMethods: $($results | Measure-Object -Property AsyncMethods -Sum | Select -ExpandProperty Sum)"
Write-Host "  Awaits: $($results | Measure-Object -Property Awaits -Sum | Select -ExpandProperty Sum)"
Write-Host "  Updates: $($results | Measure-Object -Property Updates -Sum | Select -ExpandProperty Sum)"
Write-Host "  FixedUpdates: $($results | Measure-Object -Property FixedUpdates -Sum | Select -ExpandProperty Sum)"
Write-Host "  Awakes: $($results | Measure-Object -Property Awakes -Sum | Select -ExpandProperty Sum)"
Write-Host "  Starts: $($results | Measure-Object -Property Starts -Sum | Select -ExpandProperty Sum)"
Write-Host "  OnDestroys: $($results | Measure-Object -Property OnDestroys -Sum | Select -ExpandProperty Sum)"
Write-Host "  MonoBehaviours: $($results | Where-Object { $_.IsMonoBehaviour } | Measure-Object | Select -ExpandProperty Count)"
Write-Host "  ScriptableObjects: $($results | Where-Object { $_.IsScriptableObject } | Measure-Object | Select -ExpandProperty Count)"
Write-Host "  Raycasts: $($results | Measure-Object -Property Raycasts -Sum | Select -ExpandProperty Sum)"
Write-Host ""

Write-Host "## PER-FILE DETAIL:"
$results | Format-Table File, Lines, Classes, Methods, EmptyMethods, ThrowOnlyMethods, NotImplException, TODOs, FIXMEs, HACKs, SerializeFields, RequireComponents, ProtoMembers, ProtoContracts, MessageIdRefs, EventDecls, EventSubs, Coroutines, AsyncMethods, Updates, FixedUpdates, Awakes, Starts, OnDestroys, IsMonoBehaviour, IsScriptableObject, Raycasts -AutoSize

$results | Export-Csv -Path 'C:\FFNOVA\Reports\FFNOVA\VALIDATED_CSHARP_AUDIT.csv' -NoTypeInformation
Write-Host ""
Write-Host "Exported to VALIDATED_CSHARP_AUDIT.csv"