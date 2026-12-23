# Detailed Protocol Compatibility Check
Write-Host "=== PROTOCOL COMPATIBILITY DETAILED CHECK ==="
Write-Host ""

# C# Messages.cs
$csharpProto = Get-Content 'C:\FFNOVA\Assets\Scripts\Protocol\Messages.cs' -Raw

# Extract MessageId enum
$enumMatch = [regex]::Match($csharpProto, 'enum MessageId\s*\{([^}]+)\}')
if ($enumMatch.Success) {
    $enumContent = $enumMatch.Groups[1].Value
    Write-Host "C# MessageId Enum Content:"
    Write-Host $enumContent
    Write-Host ""
    
    $ids = [regex]::Matches($enumContent, '(\w+)\s*=\s*(\d+)')
    Write-Host "C# Message IDs ($($ids.Count)):"
    foreach ($m in $ids) {
        Write-Host "  $($m.Groups[1].Value) = $($m.Groups[2].Value)"
    }
} else {
    Write-Host "Could not find MessageId enum"
}
Write-Host ""

# Go messageid.go
$goMsgIds = Get-Content 'C:\FFNOVA\Backend\protocol\messageid.go' -Raw
$goIds = [regex]::Matches($goMsgIds, 'MessageId_(\w+)\s*MessageId\s*=\s*(\d+)')
Write-Host "Go MessageId Constants ($($goIds.Count)):"
foreach ($m in $goIds) {
    Write-Host "  $($m.Groups[1].Value) = $($m.Groups[2].Value)"
}
Write-Host ""

# Go messages.proto
$goProto = Get-Content 'C:\FFNOVA\Backend\protocol\messages.proto' -Raw
$protoMsgs = [regex]::Matches($goProto, 'message\s+(\w+)')
Write-Host "Go Protobuf Messages ($($protoMsgs.Count)):"
foreach ($m in $protoMsgs) {
    Write-Host "  $($m.Groups[1].Value)"
}
Write-Host ""

# Cross-reference
Write-Host "=== CROSS-REFERENCE ==="
Write-Host ""

$csharpIds = @{}
$ids = [regex]::Matches($enumContent, '(\w+)\s*=\s*(\d+)')
foreach ($m in $ids) {
    $csharpIds[$m.Groups[1].Value] = [int]$m.Groups[2].Value
}

$goIds = @{}
$goMatches = [regex]::Matches($goMsgIds, 'MessageId_(\w+)\s*MessageId\s*=\s*(\d+)')
foreach ($m in $goMatches) {
    $goIds[$m.Groups[1].Value] = [int]$m.Groups[2].Value
}

Write-Host "Message ID Comparison:"
foreach ($name in $csharpIds.Keys) {
    $csVal = $csharpIds[$name]
    if ($goIds.ContainsKey($name)) {
        $goVal = $goIds[$name]
        if ($csVal -eq $goVal) {
            Write-Host "  MATCH: $name = $csVal"
        } else {
            Write-Host ("  MISMATCH: {0}: C#={1} vs Go={2}" -f $name, $csVal, $goVal)
        }
    } else {
        Write-Host ("  MISSING IN GO: {0} = {1}" -f $name, $csVal)
    }
}

foreach ($name in $goIds.Keys) {
    if (-not $csharpIds.ContainsKey($name)) {
        $goVal = $goIds[$name]
        Write-Host ("  MISSING IN C#: {0} = {1}" -f $name, $goVal)
    }
}

Write-Host ""
Write-Host "=== PROTOBUF FIELD NUMBERS ==="

# C# ProtoMember numbers
$protoMembers = [regex]::Matches($csharpProto, '\[ProtoMember\((\d+)\)\]')
$csharpFields = @()
foreach ($m in $protoMembers) {
    $csharpFields += [int]$m.Groups[1].Value
}
$csharpFields = $csharpFields | Sort-Object | Get-Unique
Write-Host "C# ProtoMember numbers ($($csharpFields.Count) unique): $($csharpFields -join ', ')"

# Go proto field numbers
$protoFields = [regex]::Matches($goProto, '=\s*(\d+)\s*;')
$goFields = @()
foreach ($m in $protoFields) {
    $goFields += [int]$m.Groups[1].Value
}
$goFields = $goFields | Sort-Object | Get-Unique
Write-Host "Go proto field numbers ($($goFields.Count) unique): $($goFields -join ', ')"

Write-Host ""
Write-Host "=== PROTOBUF MESSAGE TYPES ==="

# C# ProtoContract classes
$protoContracts = [regex]::Matches($csharpProto, '\[ProtoContract\]\s*(?:public\s+)?class\s+(\w+)')
Write-Host "C# ProtoContract Classes ($($protoContracts.Count)):"
foreach ($m in $protoContracts) {
    Write-Host "  $($m.Groups[1].Value)"
}

# Go proto messages
$goMsgs = [regex]::Matches($goProto, 'message\s+(\w+)')
Write-Host "Go Protobuf Messages ($($goMsgs.Count)):"
foreach ($m in $goMsgs) {
    Write-Host "  $($m.Groups[1].Value)"
}