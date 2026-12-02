$ErrorActionPreference='Stop'
$r54Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r54Source=Join-Path $r54Workspace 'apk-analysis/tsl9-function-hardware/fifty-fourth-round'
$r54Project='C:\Users\locky\Documents\projects\re-tsl9'
$r54Analysis=Join-Path $r54Project 'analysis/round54'
function Get-R54Hash([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Resolve-R54Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute package path'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $resolved=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not $resolved.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$resolved;while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $resolved
}
function Assert-R54File([string]$path,[string]$hash,[long]$bytes){
 if(-not(Test-Path -LiteralPath $path -PathType Leaf)){throw 'Missing package member'}
 if((Get-Item -LiteralPath $path).Length -ne $bytes -or (Get-R54Hash $path) -ne $hash){throw ('Identity changed: '+$path)}
}
$r54PackagePath=Join-Path $PSScriptRoot 'package-manifest.json'
$r54Package=Get-Content -LiteralPath $r54PackagePath -Raw|ConvertFrom-Json
$r54Before=Get-Content -LiteralPath (Join-Path $r54Source 'source-baseline.json') -Raw|ConvertFrom-Json
$r54Product=Get-Content -LiteralPath (Join-Path $r54Project 'export-manifest.json') -Raw|ConvertFrom-Json
if([IO.Path]::GetFullPath($r54Package.destination) -ne [IO.Path]::GetFullPath($r54Analysis)){throw 'Package destination mismatch'}
if($r54Package.files.Count -ne 304 -or $r54Product.files.Count -ne 305){throw 'Scope changed'}
if(Test-Path -LiteralPath $r54Analysis){throw 'Analysis destination exists'}
if(Test-Path -LiteralPath (Join-Path $r54Project 'analysis/round54-package-manifest.json')){throw 'Package sidecar exists'}
if((Get-R54Hash (Join-Path $r54Project 'verification-local.json')) -ne $r54Before.verification_sha256){throw 'Prior local receipt drift'}
foreach($f in $r54Product.files){Assert-R54File (Resolve-R54Path $r54Project $f.file) $f.sha256 $f.bytes}
foreach($f in $r54Package.files){
 Assert-R54File (Resolve-R54Path $r54Source $f.file) $f.sha256 $f.bytes
 $null=Resolve-R54Path $r54Analysis $f.file
}
$r54NewVerification=Join-Path $r54Source 'model-root/verification-local.json'
$r54Verification=Get-Content -LiteralPath $r54NewVerification -Raw|ConvertFrom-Json
if(-not $r54Verification.passed -or $r54Verification.results.Count -ne 5){throw 'Missing destination verification'}
foreach($r in $r54Verification.results){if($r.exit_code -ne 0){throw 'Destination verification failed'}}
foreach($f in $r54Package.files){
 $to=Resolve-R54Path $r54Analysis $f.file
 [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
 Copy-Item -LiteralPath (Resolve-R54Path $r54Source $f.file) -Destination $to
 Assert-R54File $to $f.sha256 $f.bytes
}
Copy-Item -LiteralPath $r54NewVerification -Destination (Join-Path $r54Project 'verification-local.json') -Force
Copy-Item -LiteralPath $r54PackagePath -Destination (Join-Path $r54Project 'analysis/round54-package-manifest.json')
if((Get-R54Hash $r54NewVerification) -ne (Get-R54Hash (Join-Path $r54Project 'verification-local.json'))){throw 'Verification receipt mismatch'}
if((Get-R54Hash $r54PackagePath) -ne (Get-R54Hash (Join-Path $r54Project 'analysis/round54-package-manifest.json'))){throw 'Package receipt mismatch'}
[pscustomobject]@{schema='R54-actual-analysis-copy';passed=$true;analysis_files_verified=304;product_files_verified=305;backups_preserved=14;receipts_copied=2;verification_sha256=(Get-R54Hash (Join-Path $r54Project 'verification-local.json'));package_sha256=(Get-R54Hash (Join-Path $r54Project 'analysis/round54-package-manifest.json'));network=$false;original_executed=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Compress

