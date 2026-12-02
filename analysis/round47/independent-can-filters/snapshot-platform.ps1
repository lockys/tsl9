$ErrorActionPreference='Stop'
$r47Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r47Round=[IO.Path]::GetFullPath((Join-Path $r47Own '..'))
$r47Model=[IO.Path]::GetFullPath((Join-Path $r47Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R47File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r47Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r47Freeze=Get-Content -Raw -LiteralPath (Join-Path $r47Round 'native-freeze-platform.json') | ConvertFrom-Json
$r47Rows=@();$r47Excluded=@()
foreach($entry in $r47Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r47Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r47Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected dependency outside model root'}
 $r47Rows+=@(Copy-R47File $path (Join-Path (Join-Path $r47Own 'platform-input') ([IO.Path]::GetRelativePath($r47Model,$path))))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r47Rows+=@(Copy-R47File (Join-Path $r47Round $leaf) (Join-Path (Join-Path $r47Own 'platform-input') $leaf))}
$r47Alias=@();$r47Aux=@();$r47Unit='target_can_transmit';$r47Verifier='verify-target-can-transmit-native.ps1'
foreach($stage in @('red','green')){
 $receipt=Get-Content -Raw -LiteralPath (Join-Path $r47Round ('alias-'+$stage+'-tx-c.json')) | ConvertFrom-Json
 foreach($leaf in @(($r47Unit+'.c'),($r47Unit+'.h'),$r47Verifier)){
  $candidate=Join-Path (Join-Path $r47Round 'alias-red-snapshot') $leaf
  $source=if($stage -eq 'red' -and (Test-Path -LiteralPath $candidate)){$candidate}else{Join-Path $r47Model $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})}
  $identity=@($receipt.source_sha256.PSObject.Properties|Where-Object {[IO.Path]::GetFileName($_.Name) -eq $leaf})
  if($identity.Count -ne 1 -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $identity[0].Value){throw 'Exact RED/GREEN preimage missing'}
  $base=Join-Path (Join-Path $r47Own ('alias-'+$stage+'-input')) $r47Unit
  $r47Alias+=@(Copy-R47File $source (Join-Path $base $(if($leaf.EndsWith('.ps1')){$leaf}else{'src/'+$leaf})))
 }
 foreach($mode in @('c','cpp')){$leaf='alias-'+$stage+'-tx-'+$mode+'.json';$r47Aux+=@(Copy-R47File (Join-Path $r47Round $leaf) (Join-Path $r47Own ('parent-'+$leaf)))}
}
$r47Aux+=@(Copy-R47File (Join-Path $r47Round 'native-freeze-platform.json') (Join-Path $r47Own 'parent-native-freeze-platform.json'))
[pscustomobject]@{platform=[pscustomobject]@{items=$r47Rows;original_bin_copied=$false;guarded_not_copied=$r47Excluded};aliases=[pscustomobject]@{files=$r47Alias;auxiliary=$r47Aux;unchanged_header_verified_against_RED_producer_digest=$true};script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress
