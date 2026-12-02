$ErrorActionPreference='Stop'
$r50Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r50Round=[IO.Path]::GetFullPath((Join-Path $r50Own '..'))
function Copy-R50Unit([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r50Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Copy guard failed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r50Freeze=Join-Path $r50Round 'native-freeze-unit.json'
$r50Unit=Get-Content -Raw -LiteralPath $r50Freeze | ConvertFrom-Json
$r50Rows=@();$r50Copied=0
foreach($entry in $r50Unit.source_sha256.PSObject.Properties){
 $source=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 $leaf=[IO.Path]::GetFileName($source)
 if($leaf -eq 'TSL9-runtime-api-payload.bin'){continue}
 if([IO.Path]::GetExtension($leaf) -notin @('.c','.h','.ps1')){throw 'Unexpected frozen unit source'}
 $r50Rows+=@(Copy-R50Unit (Join-Path (Join-Path $r50Round 'red-snapshot') $leaf) (Join-Path (Join-Path $r50Own 'red-input') $leaf))
 $r50Rows+=@(Copy-R50Unit $source (Join-Path (Join-Path $r50Own 'green-input') $leaf))
 $r50Copied++
}
if($r50Copied -ne 3){throw 'Expected exact C/header/verifier unit inputs'}
$r50Aux=@(Copy-R50Unit $r50Freeze (Join-Path $r50Own 'parent-native-freeze-unit.json'))
[pscustomobject]@{copies=$r50Rows;auxiliary=$r50Aux;source_freeze_guards_verified=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 6 -Compress


