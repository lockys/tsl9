$ErrorActionPreference='Stop'
$r49Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r49Round=[IO.Path]::GetFullPath((Join-Path $r49Own '..'))
function Copy-R49Unit([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r49Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Copy guard failed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r49Freeze=Join-Path $r49Round 'native-freeze-unit.json'
$r49Unit=Get-Content -Raw -LiteralPath $r49Freeze | ConvertFrom-Json
$r49Rows=@();$r49Copied=0
foreach($entry in $r49Unit.source_sha256.PSObject.Properties){
 $source=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 $leaf=[IO.Path]::GetFileName($source)
 if($leaf -eq 'TSL9-runtime-api-payload.bin'){continue}
 if([IO.Path]::GetExtension($leaf) -notin @('.c','.h','.ps1')){throw 'Unexpected frozen unit source'}
 $r49Rows+=@(Copy-R49Unit (Join-Path (Join-Path $r49Round 'red-snapshot') $leaf) (Join-Path (Join-Path $r49Own 'red-input') $leaf))
 $r49Rows+=@(Copy-R49Unit $source (Join-Path (Join-Path $r49Own 'green-input') $leaf))
 $r49Copied++
}
if($r49Copied -ne 3){throw 'Expected exact C/header/verifier unit inputs'}
$r49Aux=@(Copy-R49Unit $r49Freeze (Join-Path $r49Own 'parent-native-freeze-unit.json'))
[pscustomobject]@{copies=$r49Rows;auxiliary=$r49Aux;source_freeze_guards_verified=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 6 -Compress


