$ErrorActionPreference='Stop'
$r51Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r51Round=[IO.Path]::GetFullPath((Join-Path $r51Own '..'))
$r51Model=[IO.Path]::GetFullPath((Join-Path $r51Round 'model-root/experiments/tsl9-contract-model'))
function Copy-R51File([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r51Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Snapshot hash mismatch'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r51Freeze=Get-Content -Raw -LiteralPath (Join-Path $r51Round 'native-freeze-platform.json') | ConvertFrom-Json
$r51Rows=@();$r51Excluded=@()
foreach($entry in $r51Freeze.source_sha256.PSObject.Properties){
 $path=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 if([IO.Path]::GetFileName($path) -eq 'TSL9-runtime-api-payload.bin'){$r51Excluded+=@([pscustomobject]@{source=$path;sha256=$entry.Value;not_copied=$true});continue}
 if(-not $path.StartsWith($r51Model+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected dependency outside model root'}
 $r51Rows+=@(Copy-R51File $path (Join-Path (Join-Path $r51Own 'platform-input') ([IO.Path]::GetRelativePath($r51Model,$path))))
}
foreach($mode in @('c','cpp')){$leaf='stage-image-platform-native-'+$mode+'.json';$r51Rows+=@(Copy-R51File (Join-Path $r51Round $leaf) (Join-Path (Join-Path $r51Own 'platform-input') $leaf))}
$r51Aux=@(Copy-R51File (Join-Path $r51Round 'native-freeze-platform.json') (Join-Path $r51Own 'parent-native-freeze-platform.json'))
[pscustomobject]@{items=$r51Rows;auxiliary=$r51Aux;original_bin_copied=$false;guarded_not_copied=$r51Excluded;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 7 -Compress

