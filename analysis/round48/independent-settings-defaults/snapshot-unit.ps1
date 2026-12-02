$ErrorActionPreference='Stop'
$r48Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r48Round=[IO.Path]::GetFullPath((Join-Path $r48Own '..'))
function Copy-R48Unit([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r48Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Copy guard failed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r48Freeze=Join-Path $r48Round 'native-freeze-unit.json'
$r48Unit=Get-Content -Raw -LiteralPath $r48Freeze | ConvertFrom-Json
$r48Rows=@();$r48Copied=0
foreach($entry in $r48Unit.source_sha256.PSObject.Properties){
 $source=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 $leaf=[IO.Path]::GetFileName($source)
 if($leaf -eq 'TSL9-runtime-api-payload.bin'){continue}
 if([IO.Path]::GetExtension($leaf) -notin @('.c','.h','.ps1')){throw 'Unexpected frozen unit source'}
 $r48Rows+=@(Copy-R48Unit (Join-Path (Join-Path $r48Round 'red-snapshot') $leaf) (Join-Path (Join-Path $r48Own 'red-input') $leaf))
 $r48Rows+=@(Copy-R48Unit $source (Join-Path (Join-Path $r48Own 'green-input') $leaf))
 $r48Copied++
}
if($r48Copied -ne 3){throw 'Expected exact C/header/verifier unit inputs'}
$r48Aux=@(Copy-R48Unit $r48Freeze (Join-Path $r48Own 'parent-native-freeze-unit.json'))
[pscustomobject]@{copies=$r48Rows;auxiliary=$r48Aux;source_freeze_guards_verified=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 6 -Compress

