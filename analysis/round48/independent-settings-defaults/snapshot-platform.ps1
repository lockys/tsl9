$ErrorActionPreference='Stop'
$r48Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r48Round=[IO.Path]::GetFullPath((Join-Path $r48Own '..'))
$r48Model=[IO.Path]::GetFullPath((Join-Path $r48Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R48File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r48Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r48Freeze=Get-Content -Raw -LiteralPath (Join-Path $r48Round 'native-freeze-platform.json') | ConvertFrom-Json
$r48Rows=@();$r48Excluded=@()
foreach($entry in $r48Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r48Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r48Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected dependency outside model root'}
 $r48Rows+=@(Copy-R48File $path (Join-Path (Join-Path $r48Own 'platform-input') ([IO.Path]::GetRelativePath($r48Model,$path))))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r48Rows+=@(Copy-R48File (Join-Path $r48Round $leaf) (Join-Path (Join-Path $r48Own 'platform-input') $leaf))}
$r48Alias=@();$r48Aux=@();$r48Unit='target_config_storage';$r48Verifier='verify-target-config-storage-native.ps1'
foreach($stage in @('red','green')){
 $receipt=Get-Content -Raw -LiteralPath (Join-Path $r48Round ('alias-'+$stage+'-config-c.json')) | ConvertFrom-Json
 foreach($leaf in @(($r48Unit+'.c'),($r48Unit+'.h'),$r48Verifier)){
  $candidate=Join-Path (Join-Path $r48Round 'alias-red-snapshot') $leaf
  $source=if($stage -eq 'red' -and (Test-Path -LiteralPath $candidate)){$candidate}else{Join-Path $r48Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
  $identity=@($receipt.source_sha256.PSObject.Properties|Where-Object {[IO.Path]::GetFileName($_.Name) -eq $leaf})
  if($identity.Count -ne 1 -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $identity[0].Value){throw 'Exact RED/GREEN preimage missing'}
  $base=Join-Path (Join-Path $r48Own ('alias-'+$stage+'-input')) $r48Unit
  $r48Alias+=@(Copy-R48File $source (Join-Path $base $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})))
 }
 foreach($mode in @('c','cpp')){$leaf='alias-'+$stage+'-config-'+$mode+'.json';$r48Aux+=@(Copy-R48File (Join-Path $r48Round $leaf) (Join-Path $r48Own ('parent-'+$leaf)))}
}
$r48Aux+=@(Copy-R48File (Join-Path $r48Round 'native-freeze-platform.json') (Join-Path $r48Own 'parent-native-freeze-platform.json'))
[pscustomobject]@{platform=[pscustomobject]@{items=$r48Rows;original_bin_copied=$false;guarded_not_copied=$r48Excluded};aliases=[pscustomobject]@{files=$r48Alias;auxiliary=$r48Aux;unchanged_header_verified_against_RED_producer_digest=$true};script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress

