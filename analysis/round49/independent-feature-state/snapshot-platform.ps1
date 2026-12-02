$ErrorActionPreference='Stop'
$r49Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r49Round=[IO.Path]::GetFullPath((Join-Path $r49Own '..'))
$r49Model=[IO.Path]::GetFullPath((Join-Path $r49Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R49File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r49Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r49Freeze=Get-Content -Raw -LiteralPath (Join-Path $r49Round 'native-freeze-platform.json') | ConvertFrom-Json
$r49Rows=@();$r49Excluded=@()
foreach($entry in $r49Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r49Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r49Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected dependency outside model root'}
 $r49Rows+=@(Copy-R49File $path (Join-Path (Join-Path $r49Own 'platform-input') ([IO.Path]::GetRelativePath($r49Model,$path))))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r49Rows+=@(Copy-R49File (Join-Path $r49Round $leaf) (Join-Path (Join-Path $r49Own 'platform-input') $leaf))}
$r49Alias=@();$r49Aux=@();$r49Unit='target_can_transmit';$r49Verifier='verify-target-can-transmit-native.ps1'
foreach($stage in @('red','green')){
 $receipt=Get-Content -Raw -LiteralPath (Join-Path $r49Round ('alias-'+$stage+'-tx-c.json')) | ConvertFrom-Json
 foreach($leaf in @(($r49Unit+'.c'),($r49Unit+'.h'),$r49Verifier)){
  $candidate=Join-Path (Join-Path $r49Round 'alias-red-snapshot') $leaf
  $source=if($stage -eq 'red' -and (Test-Path -LiteralPath $candidate)){$candidate}else{Join-Path $r49Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
  $identity=@($receipt.source_sha256.PSObject.Properties|Where-Object {[IO.Path]::GetFileName($_.Name) -eq $leaf})
  if($identity.Count -ne 1 -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $identity[0].Value){throw 'Exact RED/GREEN preimage missing'}
  $base=Join-Path (Join-Path $r49Own ('alias-'+$stage+'-input')) $r49Unit
  $r49Alias+=@(Copy-R49File $source (Join-Path $base $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})))
 }
 foreach($mode in @('c','cpp')){$leaf='alias-'+$stage+'-tx-'+$mode+'.json';$r49Aux+=@(Copy-R49File (Join-Path $r49Round $leaf) (Join-Path $r49Own ('parent-'+$leaf)))}
}
$r49Aux+=@(Copy-R49File (Join-Path $r49Round 'native-freeze-platform.json') (Join-Path $r49Own 'parent-native-freeze-platform.json'))
[pscustomobject]@{platform=[pscustomobject]@{items=$r49Rows;original_bin_copied=$false;guarded_not_copied=$r49Excluded};aliases=[pscustomobject]@{files=$r49Alias;auxiliary=$r49Aux;unchanged_header_verified_against_RED_producer_digest=$true};script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress


