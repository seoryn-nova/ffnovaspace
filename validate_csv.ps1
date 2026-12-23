# Validate COMPLETE_IMPLEMENTATION_MATRIX.csv
$csv = Import-Csv 'C:\FFNOVA\Reports\FFNOVA\COMPLETE_IMPLEMENTATION_MATRIX.csv'
Write-Host 'COMPLETE_IMPLEMENTATION_MATRIX.csv:'
Write-Host "  Row count: $($csv.Count)"
Write-Host "  Columns: $($csv[0].PSObject.Properties.Count)"
$csv | ForEach-Object { 
  if ($_.Classes -notmatch '^\d+$' -and $_.Classes -ne '') { Write-Host "  Invalid Classes: $_" }
  if ($_.Methods -notmatch '^\d+$' -and $_.Methods -ne '') { Write-Host "  Invalid Methods: $_" }
  if ($_.InCsproj -notmatch '^(True|False)$') { Write-Host "  Invalid InCsproj: $_" }
}
Write-Host ""

# Validate CSharp_Detailed_Audit.csv
$csv2 = Import-Csv 'C:\FFNOVA\Reports\FFNOVA\CSharp_Detailed_Audit.csv'
Write-Host 'CSharp_Detailed_Audit.csv:'
Write-Host "  Row count: $($csv2.Count)"
Write-Host "  Columns: $($csv2[0].PSObject.Properties.Count)"
$csv2 | ForEach-Object { 
  if ($_.Classes -notmatch '^\d+$' -and $_.Classes -ne '') { Write-Host "  Invalid Classes: $_" }
  if ($_.Methods -notmatch '^\d+$' -and $_.Methods -ne '') { Write-Host "  Invalid Methods: $_" }
}
Write-Host ""

# Validate CSharp_Implementation_Audit.csv
$csv3 = Import-Csv 'C:\FFNOVA\Reports\FFNOVA\CSharp_Implementation_Audit.csv'
Write-Host 'CSharp_Implementation_Audit.csv:'
Write-Host "  Row count: $($csv3.Count)"
Write-Host "  Columns: $($csv3[0].PSObject.Properties.Count)"
$csv3 | ForEach-Object { 
  if ($_.ClassCount -notmatch '^\d+$' -and $_.ClassCount -ne '') { Write-Host "  Invalid ClassCount: $_" }
  if ($_.MethodCount -notmatch '^\d+$' -and $_.MethodCount -ne '') { Write-Host "  Invalid MethodCount: $_" }
}