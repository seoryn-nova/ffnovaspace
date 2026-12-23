# FFNOVA full Assets uploader for GitHub.
# Run from C:\FFNOVA or place this script in the project root.
# Creates one commit + one push per batch, each capped below GitHub's 2 GB push limit.
# Does not modify or delete any source asset.

$ErrorActionPreference = 'Stop'
$Root = 'C:\FFNOVA'
$AssetsRoot = Join-Path $Root 'Assets'
$RemoteExpected = 'https://github.com/seoryn-nova/ffnovaspace.git'
$BatchLimitBytes = [int64](1.45 * 1GB)

function Invoke-Git {
    param([Parameter(Mandatory=$true)][string[]]$GitArgs)
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed (exit $LASTEXITCODE): git $($GitArgs -join ' ')"
    }
}

function Get-ItemBytes {
    param([System.IO.FileSystemInfo]$Item)
    if (-not $Item.PSIsContainer) { return [int64]$Item.Length }
    $sum = (Get-ChildItem -LiteralPath $Item.FullName -File -Recurse -Force -ErrorAction Stop | Measure-Object -Property Length -Sum).Sum
    if ($null -eq $sum) { return [int64]0 }
    return [int64]$sum
}

try {
    if (-not (Test-Path -LiteralPath $AssetsRoot -PathType Container)) { throw "Assets folder not found: $AssetsRoot" }
    if (-not (Test-Path -LiteralPath (Join-Path $Root '.git') -PathType Container)) { throw 'Git repository is not initialized in C:\FFNOVA.' }

    $oldLocation = Get-Location
    Set-Location -LiteralPath $Root

    $branch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw "Expected branch main; current branch is '$branch'." }

    $remote = (& git remote get-url origin).Trim()
    if ($LASTEXITCODE -ne 0 -or $remote -ne $RemoteExpected) { throw "Unexpected origin remote: '$remote'. Expected '$RemoteExpected'." }

    $porcelain = @(& git status --porcelain)
    if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect Git status.' }
    # Untracked files are allowed because this script stages only explicit Assets and input paths.
    # Any staged or modified tracked path must be handled separately to prevent accidental commits.
    $unexpectedTrackedChanges = @($porcelain | Where-Object { $_.Length -ge 2 -and $_.Substring(0,2) -ne '??' })
    if ($unexpectedTrackedChanges.Count -gt 0) {
        $unexpectedTrackedChanges | Write-Host
        throw 'Staged or modified tracked files exist. Resolve them before the bulk upload.'
    }

    $allAssetFiles = @(Get-ChildItem -LiteralPath $AssetsRoot -File -Recurse -Force -ErrorAction Stop)
    $oversized = @($allAssetFiles | Where-Object { $_.Length -ge 100MB })
    if ($oversized.Count -gt 0) {
        $oversized | Select-Object FullName, @{N='SizeMB';E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
        throw 'At least one asset is >=100 MB. Git LFS decision is required before upload.'
    }

    $entries = [System.Collections.Generic.List[object]]::new()
    $pairedMeta = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)

    foreach ($dir in (Get-ChildItem -LiteralPath $AssetsRoot -Directory -Force | Sort-Object Name)) {
        $relative = 'Assets/' + $dir.Name
        $bytes = Get-ItemBytes -Item $dir
        $expectedFiles = @(Get-ChildItem -LiteralPath $dir.FullName -File -Recurse -Force -ErrorAction Stop).Count
        $paths = [System.Collections.Generic.List[string]]::new()
        $paths.Add($relative)
        $metaPath = Join-Path $AssetsRoot ($dir.Name + '.meta')
        if (Test-Path -LiteralPath $metaPath -PathType Leaf) {
            $metaFile = Get-Item -LiteralPath $metaPath -Force
            $bytes += [int64]$metaFile.Length
            $expectedFiles += 1
            $paths.Add('Assets/' + $dir.Name + '.meta')
            [void]$pairedMeta.Add($metaPath)
        }
        if ($bytes -gt $BatchLimitBytes) { throw "Single Assets directory exceeds the 1.45 GB batch limit: $relative" }
        $entries.Add([PSCustomObject]@{ Label=$relative; Bytes=[int64]$bytes; ExpectedFiles=[int]$expectedFiles; Paths=@($paths) })
    }

    foreach ($file in (Get-ChildItem -LiteralPath $AssetsRoot -File -Force | Sort-Object Name)) {
        if ($pairedMeta.Contains($file.FullName)) { continue }
        $relative = 'Assets/' + $file.Name
        if ($file.Length -gt $BatchLimitBytes) { throw "Top-level Assets file exceeds batch limit: $relative" }
        $entries.Add([PSCustomObject]@{ Label=$relative; Bytes=[int64]$file.Length; ExpectedFiles=1; Paths=@($relative) })
    }

    if ($entries.Count -eq 0) { throw 'No Assets entries found.' }

    # Greedy bin packing by descending source size; includes matching top-level .meta sidecars.
    $groups = [System.Collections.Generic.List[object]]::new()
    $current = [System.Collections.Generic.List[object]]::new()
    [int64]$currentBytes = 0
    foreach ($entry in ($entries | Sort-Object Bytes -Descending)) {
        if ($current.Count -gt 0 -and ($currentBytes + $entry.Bytes) -gt $BatchLimitBytes) {
            $groups.Add([PSCustomObject]@{ Items=@($current.ToArray()); Bytes=$currentBytes })
            $current = [System.Collections.Generic.List[object]]::new()
            $currentBytes = 0
        }
        $current.Add($entry)
        $currentBytes += $entry.Bytes
    }
    if ($current.Count -gt 0) { $groups.Add([PSCustomObject]@{ Items=@($current.ToArray()); Bytes=$currentBytes }) }

    Write-Host "`n========== FFNOVA FULL ASSETS UPLOAD PLAN ==========" -ForegroundColor Cyan
    Write-Host "Files under Assets: $($allAssetFiles.Count)"
    Write-Host "Source size: $([math]::Round((($allAssetFiles | Measure-Object Length -Sum).Sum)/1GB,3)) GB"
    Write-Host "Directories/files grouped: $($entries.Count)"
    Write-Host "Push batches: $($groups.Count)"
    for ($i=0; $i -lt $groups.Count; $i++) {
        $labels = ($groups[$i].Items | ForEach-Object { $_.Label }) -join ', '
        Write-Host ("Batch {0}: {1:N2} GB | {2}" -f ($i+1), ($groups[$i].Bytes/1GB), $labels)
    }

    Write-Host "`nWARNING: The repository is PUBLIC. These uploads will make all selected extracted game assets downloadable by anyone." -ForegroundColor Yellow
    $confirm = Read-Host 'Type PUBLIC UPLOAD CONFIRMED to upload all Assets batches'
    if ($confirm -cne 'PUBLIC UPLOAD CONFIRMED') {
        Write-Host 'Cancelled. No Assets files were staged or uploaded.' -ForegroundColor Yellow
        Set-Location $oldLocation
        exit 0
    }

    for ($i=0; $i -lt $groups.Count; $i++) {
        $group = $groups[$i]
        $gitPaths = @()
        foreach ($entry in $group.Items) { $gitPaths += $entry.Paths }

        Write-Host "`n========== STAGING BATCH $($i+1)/$($groups.Count) ==========" -ForegroundColor Cyan
        Invoke-Git -GitArgs (@('add','--') + $gitPaths)

        $staged = @(& git diff --cached --name-only -- Assets)
        if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect staged Assets paths.' }
        $expected = [int](($group.Items | Measure-Object -Property ExpectedFiles -Sum).Sum)
        if ($staged.Count -ne $expected) {
            Write-Host "Expected files in this batch: $expected; staged Assets paths reported: $($staged.Count)" -ForegroundColor Red
            throw 'Staged file count does not match source inventory; stopped before commit.'
        }

        $batchSize = [math]::Round($group.Bytes/1GB,3)
        $message = "Import Unity Assets batch $($i+1) of $($groups.Count) ($batchSize GB)"
        Invoke-Git -GitArgs @('commit','-m',$message)
        Invoke-Git -GitArgs @('push','origin','main')

        Write-Host "BATCH $($i+1) PUSHED SUCCESSFULLY" -ForegroundColor Green
        if ($i -lt ($groups.Count-1)) { Start-Sleep -Seconds 12 }
    }

    # Upload the original 1.62.2 package/extraction and root native analysis inputs
    # after Assets, as a separate small commit. These paths are intentionally ignored
    # by .gitignore, so they are force-added only here and never deleted locally.
    $inputPaths = [System.Collections.Generic.List[string]]::new()
    $packageFolder = Join-Path $Root 'free-fire-battlegrounds-1-62-2'
    if (Test-Path -LiteralPath $packageFolder -PathType Container) { $inputPaths.Add('free-fire-battlegrounds-1-62-2') }

    foreach ($name in @('libil2cpp.so','global-metadata.dat','libunity.so','libanogs.so','libanort.so','libmain.so','libharfbuzz.so','libfreetype.so','libyoume_voice_engine.so','libFirebaseCppApp-6_16_1.so','libFirebaseCppAnalytics.so','libFirebaseCppCrashlytics.so','libFirebaseCppMessaging.so','libcrashmonitor.so')) {
        if (Test-Path -LiteralPath (Join-Path $Root $name) -PathType Leaf) { $inputPaths.Add($name) }
    }
    foreach ($name in @('FFNOVA_REPAIR_README_AR.txt','FFNOVA_UPLOAD_ALL_ASSETS.ps1','FFNOVA_ASSET_REVIEW.ps1','Assembly-CSharp.csproj.backup','cl.txt','compile_lines.txt','ffnova_files.txt','ghidra_import.bat','unity_compile.log','ghidra_import.log','ghidra_import_err.log')) {
        if (Test-Path -LiteralPath (Join-Path $Root $name) -PathType Leaf) { $inputPaths.Add($name) }
    }

    if ($inputPaths.Count -gt 0) {
        Write-Host "`n========== STAGING ORIGINAL SOURCE INPUTS ==========" -ForegroundColor Cyan
        [int64]$inputBytes = 0
        $inputFiles = [System.Collections.Generic.List[System.IO.FileInfo]]::new()
        foreach ($rel in $inputPaths) {
            $full = Join-Path $Root $rel
            if (Test-Path -LiteralPath $full -PathType Container) {
                foreach ($f in (Get-ChildItem -LiteralPath $full -File -Recurse -Force -ErrorAction Stop)) { $inputFiles.Add($f); $inputBytes += [int64]$f.Length }
            } else {
                $f = Get-Item -LiteralPath $full -Force
                $inputFiles.Add($f); $inputBytes += [int64]$f.Length
            }
        }
        $largeInput = @($inputFiles | Where-Object { $_.Length -ge 100MB })
        if ($largeInput.Count -gt 0) {
            $largeInput | Select-Object FullName, @{N='SizeMB';E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
            throw 'A source input is >=100 MB. Git LFS decision is required before upload.'
        }
        if ($inputBytes -gt $BatchLimitBytes) { throw 'Original source input bundle exceeds the 1.45 GB push batch limit.' }
        Invoke-Git -GitArgs (@('add','-f','--') + @($inputPaths.ToArray()))
        Invoke-Git -GitArgs @('commit','-m',('Import original Free Fire 1.62.2 analysis inputs ({0:N2} GB)' -f ($inputBytes/1GB)))
        Invoke-Git -GitArgs @('push','origin','main')
        Write-Host ("Original input bundle pushed: {0:N2} GB" -f ($inputBytes/1GB)) -ForegroundColor Green
    }

    Write-Host "`n========== FINAL VERIFICATION ==========" -ForegroundColor Cyan
    Invoke-Git -GitArgs @('status','--short','--branch')
    Invoke-Git -GitArgs @('log','-5','--oneline')
    Write-Host "All Assets batches and selected original analysis inputs have been pushed. Library cache and Ghidra installation remain excluded. Original files were not modified or deleted." -ForegroundColor Green
    Set-Location $oldLocation
}
catch {
    Write-Host "`nUPLOAD STOPPED: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'Already completed commits/pushes remain on GitHub. No source Assets were modified or deleted.' -ForegroundColor Yellow
    try { if ($oldLocation) { Set-Location $oldLocation } } catch {}
    exit 1
}
