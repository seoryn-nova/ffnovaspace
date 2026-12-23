$files = @(
    'C:\FFNOVA\Assets\Scripts\Core\GameBootstrap.cs',
    'C:\FFNOVA\Assets\Scripts\Core\GameFacade.cs',
    'C:\FFNOVA\Assets\Scripts\Core\SettingsManager.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\Bootstrap\GameInitializer.cs',
    'C:\FFNOVA\Assets\Scripts\Networking\NetworkService.cs',
    'C:\FFNOVA\Assets\Scripts\Networking\Transport\TcpNetworkTransport.cs',
    'C:\FFNOVA\Assets\Scripts\Networking\Protocol\ProtocolSerializer.cs',
    'C:\FFNOVA\Assets\Scripts\Protocol\Messages.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\Movement\CharacterMotor.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\Weapons\WeaponController.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\Vehicles\VehiclePhysics.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\AI\BotController.cs',
    'C:\FFNOVA\Assets\Scripts\FFNOVA\Input\MobileInputManager.cs',
    'C:\FFNOVA\Backend\protocol\messages.proto',
    'C:\FFNOVA\Backend\protocol\messageid.go',
    'C:\FFNOVA\Backend\Server\gameplay\handler.go'
)

$manifest = @()
foreach ($file in $files) {
    if (Test-Path $file) {
        $hash = Get-FileHash -Algorithm SHA256 $file
        $size = (Get-Item $file).Length
        $relPath = $file.Replace('C:\FFNOVA\', '')
        $backupPath = 'C:\FFNOVA_Backups\Phase2A2\' + $relPath.Replace('\', '_')
        $backupDir = Split-Path $backupPath
        if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory -Path $backupDir -Force | Out-Null }
        Copy-Item $file $backupPath -Force
        $manifest += [PSCustomObject]@{
            OriginalPath = $file
            BackupPath = $backupPath
            Size = $size
            SHA256 = $hash.Hash
        }
    } else {
        Write-Warning ("File not found: " + $file)
    }
}
$manifest | Export-Csv -Path 'C:\FFNOVA_Backups\Phase2A2\SOURCE_BACKUP_MANIFEST.csv' -NoTypeInformation
$manifest | Format-Table OriginalPath, Size, SHA256