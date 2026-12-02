$ErrorActionPreference='Stop'
$r50Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r50Round=[IO.Path]::GetFullPath((Join-Path $r50Own '..'))
$r50Model=[IO.Path]::GetFullPath((Join-Path $r50Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R50File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r50Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r50Freeze=Get-Content -Raw -LiteralPath (Join-Path $r50Round 'native-freeze-platform.json') | ConvertFrom-Json
$r50Rows=@();$r50Excluded=@()
foreach($entry in $r50Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r50Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r50Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected dependency outside model root'}
 $r50Rows+=@(Copy-R50File $path (Join-Path (Join-Path $r50Own 'platform-input') ([IO.Path]::GetRelativePath($r50Model,$path))))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r50Rows+=@(Copy-R50File (Join-Path $r50Round $leaf) (Join-Path (Join-Path $r50Own 'platform-input') $leaf))}
$r50Aux=@(Copy-R50File (Join-Path $r50Round 'native-freeze-platform.json') (Join-Path $r50Own 'parent-native-freeze-platform.json'))
[pscustomobject]@{items=$r50Rows;auxiliary=$r50Aux;original_bin_copied=$false;guarded_not_copied=$r50Excluded;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress

