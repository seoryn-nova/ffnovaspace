$files = @('COMPLETE_SCENE_INVENTORY.csv', 'COMPLETE_PREFAB_INVENTORY.csv', 'MONOBEHAVIOUR_SCENE_PREFAB_MAP.csv', 'SCRIPT_GUID_REFERENCE_AUDIT.csv', 'INSPECTOR_REFERENCE_READINESS.csv', 'NAVMESH_AND_GAMEPLAY_MAP_READINESS.csv', 'SCRIPTABLEOBJECT_INVENTORY.csv')
foreach ($f in $files) {
    $path = 'C:\FFNOVA\Reports\FFNOVA\Phase2A\' + $f
    $csv = Import-Csv $path
    $count = $csv.Count
    $cols = $csv[0].PSObject.Properties.Count
    Write-Host ("{0}: {1} rows, {2} columns" -f $f, $count, $cols)
}