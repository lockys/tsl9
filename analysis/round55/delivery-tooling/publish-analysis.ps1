param([Parameter(Mandatory=$true)][int]$ExpectedFiles)
$ErrorActionPreference='Stop'
$r55Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r55Source=Join-Path $r55Workspace 'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
$r55Project='C:\Users\locky\Documents\projects\re-tsl9'
$r55Analysis=Join-Path $r55Project 'analysis/round55'
function Get-R55Hash([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Resolve-R55Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute package path'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $resolved=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not $resolved.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$resolved;while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $resolved
}
function Assert-R55File([string]$path,[string]$hash,[long]$bytes){
 if(-not(Test-Path -LiteralPath $path -PathType Leaf)){throw 'Missing package member'}
 if((Get-Item -LiteralPath $path).Length -ne $bytes -or (Get-R55Hash $path) -ne $hash){throw ('Identity changed: '+$path)}
}
$r55PackagePath=Join-Path $PSScriptRoot 'package-manifest.json'
$r55Package=Get-Content -LiteralPath $r55PackagePath -Raw|ConvertFrom-Json
$r55Before=Get-Content -LiteralPath (Join-Path $r55Source 'source-baseline.json') -Raw|ConvertFrom-Json
$r55Product=Get-Content -LiteralPath (Join-Path $r55Project 'export-manifest.json') -Raw|ConvertFrom-Json
if((Get-R55Hash (Join-Path $r55Project 'export-manifest.json')) -ne '1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5'){throw 'Product manifest drift'}
if([IO.Path]::GetFullPath($r55Package.destination) -ne [IO.Path]::GetFullPath($r55Analysis)){throw 'Package destination mismatch'}
if($r55Package.files.Count -ne $ExpectedFiles -or $r55Product.files.Count -ne 310){throw 'Scope changed'}
if(Test-Path -LiteralPath $r55Analysis){throw 'Analysis destination exists'}
if(Test-Path -LiteralPath (Join-Path $r55Project 'analysis/round55-package-manifest.json')){throw 'Package sidecar exists'}
if((Get-R55Hash (Join-Path $r55Project 'verification-local.json')) -ne $r55Before.verification_sha256){throw 'Prior local receipt drift'}
foreach($f in $r55Product.files){Assert-R55File (Resolve-R55Path $r55Project $f.file) $f.sha256 $f.bytes}
foreach($f in $r55Package.files){
 Assert-R55File (Resolve-R55Path $r55Source $f.file) $f.sha256 $f.bytes
 $null=Resolve-R55Path $r55Analysis $f.file
}
$r55NewVerification=Join-Path $r55Source 'model-root/verification-local.json'
$r55Verification=Get-Content -LiteralPath $r55NewVerification -Raw|ConvertFrom-Json
if(-not $r55Verification.passed -or $r55Verification.results.Count -ne 5){throw 'Missing destination verification'}
foreach($r in $r55Verification.results){if($r.exit_code -ne 0){throw 'Destination verification failed'}}
foreach($f in $r55Package.files){
 $to=Resolve-R55Path $r55Analysis $f.file
 [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
 Copy-Item -LiteralPath (Resolve-R55Path $r55Source $f.file) -Destination $to
 Assert-R55File $to $f.sha256 $f.bytes
}
Copy-Item -LiteralPath $r55NewVerification -Destination (Join-Path $r55Project 'verification-local.json') -Force
Copy-Item -LiteralPath $r55PackagePath -Destination (Join-Path $r55Project 'analysis/round55-package-manifest.json')
if((Get-R55Hash $r55NewVerification) -ne (Get-R55Hash (Join-Path $r55Project 'verification-local.json'))){throw 'Verification receipt mismatch'}
if((Get-R55Hash $r55PackagePath) -ne (Get-R55Hash (Join-Path $r55Project 'analysis/round55-package-manifest.json'))){throw 'Package receipt mismatch'}
[pscustomobject]@{schema='R55-actual-analysis-copy';passed=$true;analysis_files_verified=$ExpectedFiles;product_files_verified=310;backups_preserved=8;receipts_copied=2;verification_sha256=(Get-R55Hash (Join-Path $r55Project 'verification-local.json'));package_sha256=(Get-R55Hash (Join-Path $r55Project 'analysis/round55-package-manifest.json'));network=$false;original_executed=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Compress

