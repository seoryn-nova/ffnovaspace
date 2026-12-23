$content = Get-Content 'C:\FFNOVA\Assets\Scripts\Core\AvatarManager.cs' -Raw
$matches = [regex]::Matches($content, '^\s*(public|internal)\s+(?:abstract\s+|sealed\s+|partial\s+)?class\s+(\w+)', [System.Text.RegularExpressions.RegexOptions]::Multiline)
foreach ($m in $matches) {
    Write-Host "Match: $($m.Groups[0].Value) -> Group3: $($m.Groups[2].Value)"
}