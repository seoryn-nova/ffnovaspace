$bytes = [System.IO.File]::ReadAllBytes('C:\FFNOVA\libil2cpp.so')
$hex = ''
for($i=0; $i -lt 16; $i++) { $hex += ('{0:X2} ' -f $bytes[$i]) }
Write-Host "ELF Header (first 16 bytes): $hex"

# Check ELF class (32-bit vs 64-bit)
$ei_class = $bytes[4]
if ($ei_class -eq 1) { Write-Host "ELF Class: 32-bit (ELFCLASS32)" }
elseif ($ei_class -eq 2) { Write-Host "ELF Class: 64-bit (ELFCLASS64)" }
else { Write-Host "ELF Class: Unknown ($ei_class)" }

# Check ELF data encoding
$ei_data = $bytes[5]
if ($ei_data -eq 1) { Write-Host "Data Encoding: Little Endian (ELFDATA2LSB)" }
elseif ($ei_data -eq 2) { Write-Host "Data Encoding: Big Endian (ELFDATA2MSB)" }
else { Write-Host "Data Encoding: Unknown ($ei_data)" }

# Check ELF version
$ei_version = $bytes[6]
Write-Host "ELF Version: $ei_version"

# Check OS/ABI
$ei_osabi = $bytes[7]
Write-Host "OS/ABI: $ei_osabi"

# Check machine type (at offset 0x12 for 32-bit, 0x12 for 64-bit but different structure)
# For 64-bit: e_machine at offset 0x12 (18)
# For 32-bit: e_machine at offset 0x12 (18)
# Let's read both as little-endian 16-bit
$e_machine = $bytes[18] + ($bytes[19] * 256)
Write-Host "e_machine (raw): $e_machine"
switch ($e_machine) {
    0xB7 { Write-Host "Machine: AARCH64 (ARM 64-bit)" }
    0x28 { Write-Host "Machine: ARM (32-bit)" }
    default { Write-Host "Machine: Unknown (0x$([Convert]::ToString($e_machine, 16)).ToUpper())" }
}