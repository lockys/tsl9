$ErrorActionPreference='Stop'
$r47Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r47Round=[IO.Path]::GetFullPath((Join-Path $r47Own '..'))
function Copy-R47Unit([string]$From,[string]$To){
 $source=[IO.Path]::GetFullPath($From);$dest=[IO.Path]::GetFullPath($To)
 if(-not $dest.StartsWith($r47Own+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Snapshot escaped owned scope'}
 $before=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
 New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest
 if($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -or $before -ne (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Copy guard failed'}
 [pscustomobject]@{source=$source;copy=$dest;sha256=$before;bytes=(Get-Item -LiteralPath $dest).Length}
}
$r47Freeze=Join-Path $r47Round 'native-freeze-unit.json'
$r47Unit=Get-Content -Raw -LiteralPath $r47Freeze | ConvertFrom-Json
$r47Rows=@();$r47Copied=0
foreach($entry in $r47Unit.source_sha256.PSObject.Properties){
 $source=[IO.Path]::GetFullPath($entry.Name)
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Frozen input changed'}
 $leaf=[IO.Path]::GetFileName($source)
 if($leaf -eq 'TSL9-runtime-api-payload.bin'){continue}
 if([IO.Path]::GetExtension($leaf) -notin @('.c','.h','.ps1')){throw 'Unexpected frozen unit source'}
 $r47Rows+=@(Copy-R47Unit (Join-Path (Join-Path $r47Round 'red-snapshot') $leaf) (Join-Path (Join-Path $r47Own 'red-input') $leaf))
 $r47Rows+=@(Copy-R47Unit $source (Join-Path (Join-Path $r47Own 'green-input') $leaf))
 $r47Copied++
}
if($r47Copied -ne 3){throw 'Expected exact C/header/verifier unit inputs'}
$r47Aux=@(Copy-R47Unit $r47Freeze (Join-Path $r47Own 'parent-native-freeze-unit.json'))
[pscustomobject]@{copies=$r47Rows;auxiliary=$r47Aux;source_freeze_guards_verified=$true;script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Depth 6 -Compress
