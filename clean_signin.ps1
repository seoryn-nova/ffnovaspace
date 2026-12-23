$content = Get-Content 'C:\FFNOVA\WebPlatform\src\app\auth\signin\page.tsx' -Raw
$content = $content -replace 'â€"', '--'
$content = $content -replace 'â€œ', '"'
$content = $content -replace 'â€', '"'
$content = $content -replace 'â€™', "'"
$content = $content -replace 'â€˜', "'"
$content = $content -replace 'â€¢', '*'
$content = $content -replace 'â€¦', '...'
$content = $content -replace 'â‚¬', 'EUR'
$content = $content -replace 'Â', ''
$content = [System.Text.RegularExpressions.Regex]::Replace($content, '[^\x00-\x7F]', '')
Set-Content 'C:\FFNOVA\WebPlatform\src\app\auth\signin\page.tsx' -Value $content -Encoding UTF8