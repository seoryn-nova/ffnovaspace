$path = 'C:\FFNOVA\free-fire-battlegrounds-1-62-2\com.dts.freefireth\lib\arm64-v8a\libil2cpp.so'
if (Test-Path $path) {
    $bytes = [System.IO.File]::ReadAllBytes($path)
    $hex = ''
    for($i=0; $i -lt 16; $i++) { $hex += ('{0:X2} ' -f $bytes[$i]) }
    Write-Host "ELF Header (first 16 bytes): $hex"

    $ei_class = $bytes[4]
    if ($ei_class -eq 1) { Write-Host "ELF Class: 32-bit (ELFCLASS32)" }
    elseif ($ei_class -eq 2) { Write-Host "ELF Class: 64-bit (ELFCLASS64)" }
    else { Write-Host "ELF Class: Unknown ($ei_class)" }

    $e_machine = $bytes[18] + ($bytes[19] * 256)
    Write-Host "e_machine (raw): $e_machine"
    if ($e_machine -eq 0xB7) { Write-Host "Machine: AARCH64 (ARM 64-bit)" }
    elseif ($e_machine -eq 0x28) { Write-Host "Machine: ARM (32-bit)" }
    else { Write-Host "Machine: Unknown (0x$([Convert]::ToString($e_machine, 16)).ToUpper())" }
} else {
    Write-Host "File not found: $path"
}