$ErrorActionPreference='Stop'
$r46Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r46Round=[IO.Path]::GetFullPath((Join-Path $r46Own '..'))
function Copy-R46Unit([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r46Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Copy guard failed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r46Freeze=Join-Path $r46Round 'native-freeze-unit.json'
$r46Unit=Get-Content -Raw -LiteralPath $r46Freeze | ConvertFrom-Json
$r46Rows=@();$r46Copied=0
foreach($entry in $r46Unit.source_sha256.PSObject.Properties){
 $source=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 $leaf=[IO.Path]::GetFileName($source)
 if($leaf -eq 'TSL9-runtime-api-payload.bin'){continue}
 if([IO.Path]::GetExtension($leaf) -notin @('.c','.h','.ps1')){throw 'Unexpected frozen unit source'}
 $r46Rows+=@(Copy-R46Unit (Join-Path (Join-Path $r46Round 'red-snapshot') $leaf) (Join-Path (Join-Path $r46Own 'red-input') $leaf))
 $r46Rows+=@(Copy-R46Unit $source (Join-Path (Join-Path $r46Own 'green-input') $leaf))
 $r46Copied++
}
if($r46Copied -ne 3){throw 'Expected exact C/header/verifier unit inputs'}
$r46Aux=@(Copy-R46Unit $r46Freeze (Join-Path $r46Own 'parent-native-freeze-unit.json'))
[pscustomobject]@{copies=$r46Rows;auxiliary=$r46Aux;source_freeze_guards_verified=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 6 -Compress
