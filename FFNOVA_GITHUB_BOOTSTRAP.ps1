# FFNOVA GitHub bootstrap — safe first push
# Run from an elevated or normal PowerShell session. No local project files are deleted.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Root = 'C:\FFNOVA'
$RemoteUrl = 'https://github.com/seoryn-nova/ffnovaspace.git'

if (-not (Test-Path -LiteralPath $Root -PathType Container)) {
    throw "Project root not found: $Root"
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Git is not installed or is not available in PATH.'
}

Push-Location $Root
try {
    Write-Host "FFNOVA repository bootstrap: $Root" -ForegroundColor Cyan

    # Basic secret-file preflight for the directories in the first upload.
    $scanRoots = @('Backend', 'Reports', 'Tools') | ForEach-Object { Join-Path $Root $_ } | Where-Object { Test-Path -LiteralPath $_ -PathType Container }
    $blockedFiles = @(
        foreach ($scanRoot in $scanRoots) {
            Get-ChildItem -LiteralPath $scanRoot -File -Recurse -Force -ErrorAction SilentlyContinue | Where-Object {
                $_.Name -match '^(\.env($|\.)|id_rsa|id_ed25519)' -or
                $_.Extension -in @('.pem', '.key', '.p12', '.pfx') -or
                $_.Name -match '(?i)(service-account|credentials)'
            }
        }
    )
    if ($blockedFiles.Count -gt 0) {
        Write-Host 'Potential credential/private-key files found. They were NOT staged:' -ForegroundColor Red
        $blockedFiles | Select-Object -ExpandProperty FullName | Write-Host
        throw 'Review/remove or relocate these sensitive files before running the bootstrap again.'
    }

    $bootstrapFiles = @('.gitignore', '.gitattributes', 'README.md', '.github\workflows\ffnova-integrity.yml')
    $existingBootstrapFiles = @($bootstrapFiles | Where-Object { Test-Path -LiteralPath (Join-Path $Root $_) })
    if ($existingBootstrapFiles.Count -gt 0) {
        throw "Refusing to overwrite existing bootstrap files: $($existingBootstrapFiles -join ', '). Review them first."
    }

    $gitIgnore = @'
# Unity-generated caches and local editor state
[Ll]ibrary/
[Tt]emp/
[Oo]bj/
[Bb]uild/
[Bb]uilds/
[Ll]ogs/
[Uu]serSettings/
[Mm]emoryCaptures/
.vs/
.idea/
.vscode/

# External reverse-engineering application installation
/ghidra_12.2_PUBLIC/

# Original game package/extraction and duplicated native analysis inputs.
# These remain untouched on the local machine; do not publish them in the public repo.
/free-fire-battlegrounds-1-62-2/
/libil2cpp.so
/global-metadata.dat
/libunity.so
/libanogs.so
/libanort.so
/libmain.so
/libharfbuzz.so
/libfreetype.so
/libyoume_voice_engine.so
/libFirebaseCppApp-6_16_1.so
/libFirebaseCppAnalytics.so
/libFirebaseCppCrashlytics.so
/libFirebaseCppMessaging.so
/libcrashmonitor.so

# Temporary/editor/log/backup files
*.log
*.tmp
*.bak
*~
.DS_Store
Thumbs.db
/Assembly-CSharp.csproj.backup

# Credentials and private keys — never publish these to a public repository
.env
.env.*
!.env.example
**/*.pem
**/*.key
**/*.p12
**/*.pfx
**/id_rsa*
**/id_ed25519*
**/*service-account*.json
**/*credentials*.json
'@

    $gitAttributes = @'
# Keep Unity GUID metadata and source/config files diffable across platforms
*.meta text eol=lf
*.cs text eol=lf
*.json text eol=lf
*.md text eol=lf
*.txt text eol=lf
*.ps1 text eol=crlf
*.py text eol=lf
*.go text eol=lf
*.yml text eol=lf
*.yaml text eol=lf
*.xml text eol=lf
*.sln text eol=crlf
*.csproj text eol=lf

# Explicit binary payloads
*.bytes -text
*.so -text
*.apk -text
*.obb -text
*.dll -text
*.resource -text
*.assets -text
*.bundle -text
*.zip -text
*.dat -text
'@

    $readme = @'
# FFNOVA | Free Fire Nova Space

Unity project baseline: Free Fire 1.62.2 / Unity 2018.4.11f1.

The repository is bootstrapped with project settings, package manifest, backend/tooling, reports, and repository validation. Unity's regenerable `Library` cache and the local Ghidra installation are intentionally excluded.

Original APK/OBB inputs and extracted native game binaries remain in the local workspace and are not included in this first public repository push. The Unity `Assets` tree will be classified before publication because this repository is temporarily public.

GitHub Actions uses standard GitHub-hosted runners (`ubuntu-latest`) for repository-integrity checks. No secrets or credentials belong in this repository.
'@

    $workflow = @'
name: FFNOVA Repository Integrity

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ffnova-integrity-${{ github.ref }}
  cancel-in-progress: true

jobs:
  project-integrity:
    name: Validate Unity project structure
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Validate project metadata
        shell: bash
        run: |
          set -euo pipefail
          test -f ProjectSettings/ProjectVersion.txt
          test -f Packages/manifest.json
          python3 - <<'PY'
          import json
          from pathlib import Path

          version_file = Path("ProjectSettings/ProjectVersion.txt")
          manifest_file = Path("Packages/manifest.json")
          version_text = version_file.read_text(encoding="utf-8", errors="replace")
          manifest = json.loads(manifest_file.read_text(encoding="utf-8"))

          if not isinstance(manifest.get("dependencies"), dict):
              raise SystemExit("Packages/manifest.json has no valid dependencies object")

          print("Unity project version file:")
          print(version_text.strip())
          print(f"Package dependencies: {len(manifest['dependencies'])}")

          assets = Path("Assets")
          if assets.is_dir():
              print("Assets directory exists in this revision.")
              print(f"Tracked metadata files: {sum(1 for _ in assets.rglob('*.meta'))}")
          else:
              print("Assets directory is not part of this bootstrap commit yet.")
          PY
'@

    Set-Content -LiteralPath (Join-Path $Root '.gitignore') -Value $gitIgnore -Encoding UTF8
    Set-Content -LiteralPath (Join-Path $Root '.gitattributes') -Value $gitAttributes -Encoding UTF8
    Set-Content -LiteralPath (Join-Path $Root 'README.md') -Value $readme -Encoding UTF8

    $workflowDir = Join-Path $Root '.github\workflows'
    New-Item -ItemType Directory -Path $workflowDir -Force | Out-Null
    Set-Content -LiteralPath (Join-Path $workflowDir 'ffnova-integrity.yml') -Value $workflow -Encoding UTF8

    # Initialize local Git repository only if it does not exist.
    if (-not (Test-Path -LiteralPath (Join-Path $Root '.git') -PathType Container)) {
        git init -b main
        if ($LASTEXITCODE -ne 0) { throw 'git init failed.' }
    }

    $currentBranch = (git branch --show-current).Trim()
    if ($currentBranch -ne 'main') {
        throw "Current local branch is '$currentBranch', not 'main'. Stop and inspect before continuing."
    }

    $remotes = @(git remote)
    if ($remotes -notcontains 'origin') {
        git remote add origin $RemoteUrl
        if ($LASTEXITCODE -ne 0) { throw 'Could not add origin remote.' }
    }
    else {
        $existingUrl = (git remote get-url origin).Trim()
        if ($existingUrl -ne $RemoteUrl) {
            throw "Origin already points to '$existingUrl'. Expected '$RemoteUrl'. No change made to the remote."
        }
    }

    # Refuse to overwrite a non-empty remote repository.
    $remoteRefs = @(git ls-remote --heads origin)
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect the GitHub remote. Check network/authentication.' }
    if ($remoteRefs.Count -gt 0) {
        throw 'GitHub main/other branches are no longer empty. Stopped before creating a conflicting history.'
    }

    # First commit intentionally contains only project-owned source/config/tooling.
    # Assets and original game packages are not published in this first public push.
    $fixedPaths = @(
        '.gitignore', '.gitattributes', 'README.md', '.github',
        'ProjectSettings', 'Packages', 'Backend', 'Reports', 'Tools'
    )
    foreach ($path in $fixedPaths) {
        if (Test-Path -LiteralPath (Join-Path $Root $path)) {
            git add -- $path
            if ($LASTEXITCODE -ne 0) { throw "git add failed for $path" }
        }
    }

    $rootCodeFiles = Get-ChildItem -LiteralPath $Root -File -Force | Where-Object {
        $_.Extension -in @('.ps1', '.py', '.go', '.sln', '.csproj') -and
        $_.Name -ne 'Assembly-CSharp.csproj.backup'
    }
    foreach ($file in $rootCodeFiles) {
        git add -- $file.Name
        if ($LASTEXITCODE -ne 0) { throw "git add failed for $($file.Name)" }
    }

    $staged = @(git diff --cached --name-only)
    if ($staged.Count -eq 0) { throw 'Nothing was staged; refusing to create an empty bootstrap commit.' }

    $authorName = (git config user.name 2>$null)
    if ([string]::IsNullOrWhiteSpace($authorName)) {
        $authorName = Read-Host 'Enter your Git commit author name'
        if ([string]::IsNullOrWhiteSpace($authorName)) { throw 'Git author name is required.' }
        git config user.name $authorName
    }
    $authorEmail = (git config user.email 2>$null)
    if ([string]::IsNullOrWhiteSpace($authorEmail)) {
        $authorEmail = Read-Host 'Enter your Git commit email (use your GitHub noreply email if preferred)'
        if ([string]::IsNullOrWhiteSpace($authorEmail)) { throw 'Git author email is required.' }
        git config user.email $authorEmail
    }

    Write-Host "`n========== STAGED BOOTSTRAP FILES ==========" -ForegroundColor Cyan
    git diff --cached --stat
    Write-Host "Staged paths: $($staged.Count)"
    Write-Host 'Assets, Library, Ghidra, and original APK/OBB inputs are not staged by this first pass.' -ForegroundColor Yellow

    $answer = Read-Host 'Type PUSH to create the bootstrap commit and push it to GitHub'
    if ($answer -cne 'PUSH') {
        Write-Host 'Stopped before commit/push. Staged files remain staged; no project files were deleted.' -ForegroundColor Yellow
        return
    }

    git commit -m 'chore: bootstrap FFNOVA repository and integrity workflow'
    if ($LASTEXITCODE -ne 0) { throw 'git commit failed.' }

    git push -u origin main
    if ($LASTEXITCODE -ne 0) { throw 'git push failed. The local commit is preserved; inspect the error before retrying.' }

    Write-Host "`nBOOTSTRAP PUSH COMPLETED." -ForegroundColor Green
    Write-Host 'Verify the commit and the Actions run at:'
    Write-Host 'https://github.com/seoryn-nova/ffnovaspace'
    Write-Host 'https://github.com/seoryn-nova/ffnovaspace/actions'
}
finally {
    Pop-Location
}
