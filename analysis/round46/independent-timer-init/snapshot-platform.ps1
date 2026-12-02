$ErrorActionPreference='Stop'
$r46Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r46Round=[IO.Path]::GetFullPath((Join-Path $r46Own '..'))
$r46Model=[IO.Path]::GetFullPath((Join-Path $r46Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R46File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r46Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot destination escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r46Freeze=Get-Content -Raw -LiteralPath (Join-Path $r46Round 'native-freeze-platform.json') | ConvertFrom-Json
$r46Rows=@();$r46Excluded=@()
foreach($entry in $r46Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen source changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r46Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r46Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected native dependency outside model root'}
 $relative=[IO.Path]::GetRelativePath($r46Model,$path)
 $r46Rows+=@(Copy-R46File $path (Join-Path (Join-Path $r46Own 'platform-input') $relative))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r46Rows+=@(Copy-R46File (Join-Path $r46Round $leaf) (Join-Path (Join-Path $r46Own 'platform-input') $leaf))}
$r46Alias=@();$r46Aux=@()
foreach($row in @(@{short='periph';unit='target_peripherals'},@{short='tx';unit='target_can_transmit'},@{short='queue';unit='target_rf_queue'})){
 $unit=$row.unit;$verifier='verify-'+$unit.Replace('_','-')+'-native.ps1'
 foreach($stage in @('red','green')){
  foreach($leaf in @(($unit+'.c'),($unit+'.h'),$verifier)){
   $source=if($stage -eq 'red'){Join-Path (Join-Path (Join-Path $r46Round 'alias-red-snapshot') $row.short) $leaf}else{Join-Path $r46Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
   $base=Join-Path (Join-Path $r46Own ('alias-'+$stage+'-input')) $unit
   $dest=Join-Path $base $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})
   $r46Alias+=@(Copy-R46File $source $dest)
  }
 }
 foreach($stage in @('red','green')){foreach($mode in @('c','cpp')){$leaf='alias-'+$stage+'-'+$row.short+'-'+$mode+'.json';$r46Aux+=@(Copy-R46File (Join-Path $r46Round $leaf) (Join-Path $r46Own ('parent-'+$leaf)))}}
}
foreach($leaf in @('native-freeze-platform.json','alias-red-snapshot-identities.json')){$r46Aux+=@(Copy-R46File (Join-Path $r46Round $leaf) (Join-Path $r46Own ('parent-'+$leaf)))}
[pscustomobject]@{platform=[pscustomobject]@{items=$r46Rows;original_bin_copied=$false;guarded_not_copied=$r46Excluded};aliases=[pscustomobject]@{files=$r46Alias;auxiliary=$r46Aux};script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress
