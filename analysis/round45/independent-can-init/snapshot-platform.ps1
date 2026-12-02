$ErrorActionPreference='Stop'
$r45Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r45Round=[IO.Path]::GetFullPath((Join-Path $r45Own '..'))
$r45Model=[IO.Path]::GetFullPath((Join-Path $r45Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R45File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r45Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot destination escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r45Freeze=Get-Content -Raw -LiteralPath (Join-Path $r45Round 'native-freeze-platform.json') | ConvertFrom-Json
$r45Rows=@();$r45Excluded=@()
foreach($entry in $r45Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen source changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r45Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r45Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected native dependency outside model root'}
 $relative=[IO.Path]::GetRelativePath($r45Model,$path)
 $r45Rows+=@(Copy-R45File $path (Join-Path (Join-Path $r45Own 'platform-input') $relative))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r45Rows+=@(Copy-R45File (Join-Path $r45Round $leaf) (Join-Path (Join-Path $r45Own 'platform-input') $leaf))}
$r45Alias=@();$r45Aux=@()
foreach($row in @(@{short='sgpio';unit='target_scheduler_gpio'},@{short='tx';unit='target_can_transmit'})){
 $unit=$row.unit;$verifier='verify-'+$unit.Replace('_','-')+'-native.ps1'
 foreach($stage in @('red','green')){
  foreach($leaf in @(($unit+'.c'),($unit+'.h'),$verifier)){
   $source=if($stage -eq 'red'){Join-Path (Join-Path (Join-Path $r45Round 'alias-red-snapshot') $row.short) $leaf}else{Join-Path $r45Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
   $base=Join-Path (Join-Path $r45Own ('alias-'+$stage+'-input')) $unit
   $dest=Join-Path $base $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})
   $r45Alias+=@(Copy-R45File $source $dest)
  }
 }
 foreach($stage in @('red','green')){foreach($mode in @('c','cpp')){$leaf='alias-'+$stage+'-'+$row.short+'-'+$mode+'.json';$r45Aux+=@(Copy-R45File (Join-Path $r45Round $leaf) (Join-Path $r45Own ('parent-'+$leaf)))}}
}
foreach($leaf in @('native-freeze-platform.json','alias-red-snapshot-identities.json')){$r45Aux+=@(Copy-R45File (Join-Path $r45Round $leaf) (Join-Path $r45Own ('parent-'+$leaf)))}
[pscustomobject]@{platform=[pscustomobject]@{items=$r45Rows;original_bin_copied=$false;guarded_not_copied=$r45Excluded};aliases=[pscustomobject]@{files=$r45Alias;auxiliary=$r45Aux};script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress
