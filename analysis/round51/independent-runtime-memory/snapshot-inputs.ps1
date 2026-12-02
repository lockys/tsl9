$ErrorActionPreference='Stop'
$r51Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r51Round=[IO.Path]::GetFullPath((Join-Path $r51Own '..'))
$r51Model=Join-Path $r51Round 'model-root/experiments/tsl9-contract-model'
function Copy-R51Input([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r51Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Escaped owned snapshot root'}
 $hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force|Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash -or (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'Input copy changed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$hash;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r51FreezePath=Join-Path $r51Round 'native-freeze-unit.json'
$r51Freeze=Get-Content -LiteralPath $r51FreezePath -Raw|ConvertFrom-Json
$r51Host=@();$r51Native=@()
foreach($kind in @('host','native')){
 $unit=if($kind -eq 'host'){'runtime_memory_layout'}else{'target_bridge_frame'}
 $verify=if($kind -eq 'host'){'verify-runtime-memory-layout.ps1'}else{'verify-target-bridge-frame-native.ps1'}
 $frozen=if($kind -eq 'host'){$r51Freeze.host_source_sha256}else{$r51Freeze.native_source_sha256}
 foreach($stage in @('red','green')){
  $redFolder=if($kind -eq 'host'){'host-red-snapshot'}else{'alias-red-snapshot'}
  $receiptName=if($kind -eq 'host'){'host-red-c.json'}else{'alias-red-c.json'}
  $redReceipt=Get-Content -LiteralPath (Join-Path $r51Round $receiptName) -Raw|ConvertFrom-Json
  foreach($leaf in @(($unit+'.c'),($unit+'.h'),$verify)){
   $source=if($stage -eq 'red'){Join-Path (Join-Path $r51Round $redFolder) $leaf}else{Join-Path $r51Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
   $map=if($stage -eq 'red'){$redReceipt.source_sha256}else{$frozen}
   $expected=@($map.PSObject.Properties|Where-Object {[IO.Path]::GetFileName($_.Name) -eq $leaf})
   if($expected.Count -ne 1 -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected[0].Value){throw 'Exact frozen input absent'}
   $row=Copy-R51Input $source (Join-Path (Join-Path $r51Own ($kind+'-'+$stage+'-input')) $leaf)
   if($kind -eq 'host'){$r51Host+=@($row)}else{$r51Native+=@($row)}
  }
 }
}
$r51Aux=@(Copy-R51Input $r51FreezePath (Join-Path $r51Own 'parent-native-freeze-unit.json'))
foreach($pair in @(@('static-evidence.json','prior-bridge-static-evidence.json'),@('peer-byte-evidence.json','prior-framer-byte-evidence.json'))){
 $source=Join-Path (Join-Path $r51Round '../fiftieth-round/independent-bridge-selector') $pair[0]
 $r51Aux+=@(Copy-R51Input $source (Join-Path $r51Own $pair[1]))
}
[pscustomobject]@{host_selected_RED_GREEN=$r51Host;native_RED_GREEN=$r51Native;auxiliary=$r51Aux;no_original_payload_copied=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Depth 6 -Compress

