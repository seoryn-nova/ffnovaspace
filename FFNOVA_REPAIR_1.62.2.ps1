[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectPath,
    [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# This utility restores ONLY three verified, empty AssetRipper script shells.
# It never edits scenes, prefabs, serialized references, or gameplay logic.

$ProjectRoot = (Resolve-Path -LiteralPath $ProjectPath).Path
$AssetsRoot = Join-Path $ProjectRoot 'Assets'
$RequiredFolders = @('Assets', 'Packages', 'ProjectSettings')
foreach ($folder in $RequiredFolders) {
    if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot $folder) -PathType Container)) {
        throw "Not a complete Unity project root: missing folder '$folder' under $ProjectRoot"
    }
}

$Scripts = @(
    [pscustomobject]@{
        Name = 'DrawCircle'
        RelativePath = 'Assets/Scripts/Assembly-CSharp/DrawCircle.cs'
        Guid = '545ce5f9d7148e8d1b7dbaf6ce8e3e6b'
        ExpectedReferences = 35
        Code = @'
using UnityEngine;

public class DrawCircle : MonoBehaviour
{
}
'@
        Meta = @'
fileFormatVersion: 2
guid: 545ce5f9d7148e8d1b7dbaf6ce8e3e6b
timeCreated: 1794858835
licenseType: Free
MonoImporter:
  serializedVersion: 2
  externalObjects: {}
  defaultReferences: []
  executionOrder: 0
  icon: {fileID: 0}
  userData:
  assetBundleName:
  assetBundleVariant:
'@
    },
    [pscustomobject]@{
        Name = 'COW.SceneHelper'
        RelativePath = 'Assets/Scripts/Assembly-CSharp/COW/SceneHelper.cs'
        Guid = '4e1c2e531ee3bd710cb2a15b4ae8bc8d'
        ExpectedReferences = 4
        Code = @'
using UnityEngine;

namespace COW
{
    public class SceneHelper : MonoBehaviour
    {
    }
}
'@
        Meta = @'
fileFormatVersion: 2
guid: 4e1c2e531ee3bd710cb2a15b4ae8bc8d
timeCreated: 1794858828
licenseType: Free
MonoImporter:
  serializedVersion: 2
  externalObjects: {}
  defaultReferences: []
  executionOrder: 0
  icon: {fileID: 0}
  userData:
  assetBundleName:
  assetBundleVariant:
'@
    },
    [pscustomobject]@{
        Name = 'DrawRectangle'
        RelativePath = 'Assets/Scripts/Assembly-CSharp/DrawRectangle.cs'
        Guid = '72b9f00c674b23367b6f7b59a204afa0'
        ExpectedReferences = 1
        Code = @'
using UnityEngine;

public class DrawRectangle : MonoBehaviour
{
}
'@
        Meta = @'
fileFormatVersion: 2
guid: 72b9f00c674b23367b6f7b59a204afa0
timeCreated: 1794858835
licenseType: Free
MonoImporter:
  serializedVersion: 2
  externalObjects: {}
  defaultReferences: []
  executionOrder: 0
  icon: {fileID: 0}
  userData:
  assetBundleName:
  assetBundleVariant:
'@
    }
)

$SerializedExtensions = @(
    '.unity', '.prefab', '.asset', '.controller', '.overridecontroller',
    '.anim', '.mat', '.mask', '.playable', '.terrainlayer',
    '.physicmaterial', '.guiskin', '.preset', '.rendertexture',
    '.lighting', '.giparams'
)
$ReferencePattern = '\bm_Script:\s*\{[^}\r\n]*?\bguid:\s*([0-9a-fA-F]{32})'
$Counts = @{}
foreach ($script in $Scripts) { $Counts[$script.Guid] = 0 }

Write-Host "Scanning serialized Unity files in: $AssetsRoot"
$SerializedFiles = Get-ChildItem -LiteralPath $AssetsRoot -Recurse -File | Where-Object {
    $SerializedExtensions -contains $_.Extension.ToLowerInvariant()
}
foreach ($file in $SerializedFiles) {
    $reader = [System.IO.StreamReader]::new($file.FullName, $true)
    try {
        while (($line = $reader.ReadLine()) -ne $null) {
            foreach ($match in [regex]::Matches($line, $ReferencePattern)) {
                $guid = $match.Groups[1].Value.ToLowerInvariant()
                if ($Counts.ContainsKey($guid)) { $Counts[$guid]++ }
            }
        }
    }
    finally { $reader.Dispose() }
}

# Refuse to run against an unexpected export. These counts were measured in the
# recovered 1.62.2 export and protect against applying the patch to the wrong build.
foreach ($script in $Scripts) {
    if ($Counts[$script.Guid] -ne $script.ExpectedReferences) {
        throw "Reference-count guard failed for $($script.Name): expected $($script.ExpectedReferences), found $($Counts[$script.Guid]). No files were changed."
    }
}

# Index all existing C# script GUIDs to detect collisions before writing anything.
$GuidIndex = @{}
Get-ChildItem -LiteralPath $AssetsRoot -Filter '*.cs.meta' -Recurse -File | ForEach-Object {
    $metaPath = $_.FullName
    $metaText = [System.IO.File]::ReadAllText($metaPath)
    $guidMatches = [regex]::Matches($metaText, '(?m)^guid:\s*([0-9a-fA-F]{32})\s*$')
    if ($guidMatches.Count -ne 1) {
        throw "Expected exactly one GUID in script metadata: $metaPath"
    }
    $existingGuid = $guidMatches[0].Groups[1].Value.ToLowerInvariant()
    if ($GuidIndex.ContainsKey($existingGuid)) {
        throw "Duplicate script GUID '$existingGuid' detected in the project. No files were changed."
    }
    $GuidIndex[$existingGuid] = $metaPath
}

$Plan = @()
foreach ($script in $Scripts) {
    $scriptPath = Join-Path $ProjectRoot $script.RelativePath
    $metaPath = "$scriptPath.meta"
    $hasScript = Test-Path -LiteralPath $scriptPath -PathType Leaf
    $hasMeta = Test-Path -LiteralPath $metaPath -PathType Leaf
    if ($hasScript -xor $hasMeta) {
        throw "Partial/conflicting target found for $($script.Name): script and .meta must either both exist or both be absent. No files were changed."
    }

    if ($GuidIndex.ContainsKey($script.Guid)) {
        $indexedPath = [System.IO.Path]::GetFullPath($GuidIndex[$script.Guid])
        $expectedMetaPath = [System.IO.Path]::GetFullPath($metaPath)
        if ($indexedPath -ne $expectedMetaPath) {
            throw "GUID collision for $($script.Name): this GUID already belongs to '$indexedPath'. No files were changed."
        }
        if (-not $hasScript -or -not $hasMeta) {
            throw "GUID index reports $($script.Name), but its target files are missing. No files were changed."
        }
        $currentMeta = [System.IO.File]::ReadAllText($metaPath)
        if ($currentMeta -notmatch "(?m)^guid:\s*$([regex]::Escape($script.Guid))\s*$") {
            throw "Existing metadata GUID mismatch for $($script.Name). No files were changed."
        }
        $Plan += [pscustomobject]@{ Name = $script.Name; References = $Counts[$script.Guid]; Status = 'already present'; ScriptPath = $scriptPath; MetaPath = $metaPath; Data = $script }
    }
    elseif ($hasScript -or $hasMeta) {
        throw "Target path already exists without the expected GUID for $($script.Name). No files were changed."
    }
    else {
        $Plan += [pscustomobject]@{ Name = $script.Name; References = $Counts[$script.Guid]; Status = 'would create'; ScriptPath = $scriptPath; MetaPath = $metaPath; Data = $script }
    }
}

Write-Host ''
Write-Host 'Preflight passed. Planned changes:'
$Plan | Select-Object Name, References, Status, ScriptPath | Format-Table -AutoSize

if (-not $Apply) {
    Write-Host 'DRY RUN ONLY: no files were changed.' -ForegroundColor Yellow
    Write-Host 'Run again with -Apply to create only the missing .cs and .cs.meta files.'
    exit 0
}

$Utf8NoBom = [System.Text.UTF8Encoding]::new($false)
foreach ($item in $Plan) {
    if ($item.Status -ne 'would create') { continue }
    $parent = Split-Path -Parent $item.ScriptPath
    [System.IO.Directory]::CreateDirectory($parent) | Out-Null
    [System.IO.File]::WriteAllText($item.ScriptPath, $item.Data.Code.Trim() + "`n", $Utf8NoBom)
    [System.IO.File]::WriteAllText($item.MetaPath, $item.Data.Meta.Trim() + "`n", $Utf8NoBom)
}

# Re-index and verify that all three GUIDs resolve to the exact expected files.
$FinalIndex = @{}
Get-ChildItem -LiteralPath $AssetsRoot -Filter '*.cs.meta' -Recurse -File | ForEach-Object {
    $metaText = [System.IO.File]::ReadAllText($_.FullName)
    $guidMatches = [regex]::Matches($metaText, '(?m)^guid:\s*([0-9a-fA-F]{32})\s*$')
    if ($guidMatches.Count -ne 1) { throw "Post-write metadata verification failed: $($_.FullName)" }
    $id = $guidMatches[0].Groups[1].Value.ToLowerInvariant()
    if ($FinalIndex.ContainsKey($id)) { throw "Post-write duplicate GUID: $id" }
    $FinalIndex[$id] = $_.FullName
}
foreach ($script in $Scripts) {
    $expected = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $script.RelativePath) + '.meta')
    if (-not $FinalIndex.ContainsKey($script.Guid) -or [System.IO.Path]::GetFullPath($FinalIndex[$script.Guid]) -ne $expected) {
        throw "Post-write GUID verification failed for $($script.Name)."
    }
}

Write-Host 'SUCCESS: all three script GUIDs now resolve to their expected .cs.meta files.' -ForegroundColor Green
Write-Host 'IMPORTANT: these are empty type shells only. Gameplay methods/logic remain unrecovered.' -ForegroundColor Yellow
