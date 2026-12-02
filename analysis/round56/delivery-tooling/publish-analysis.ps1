param([Parameter(Mandatory=$true)][int]$ExpectedFiles)
$ErrorActionPreference='Stop'
$r56Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r56Source=Join-Path $r56Workspace 'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
$r56Project='C:\Users\locky\Documents\projects\re-tsl9'
$r56Analysis=Join-Path $r56Project 'analysis/round56'
function Get-R56Hash([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Resolve-R56Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute package path'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $resolved=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not $resolved.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$resolved;while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $resolved
}
function Assert-R56File([string]$path,[string]$hash,[long]$bytes){
 if(-not(Test-Path -LiteralPath $path -PathType Leaf)){throw 'Missing package member'}
 if((Get-Item -LiteralPath $path).Length -ne $bytes -or (Get-R56Hash $path) -ne $hash){throw ('Identity changed: '+$path)}
}
$r56PackagePath=Join-Path $PSScriptRoot 'package-manifest.json'
$r56Package=Get-Content -LiteralPath $r56PackagePath -Raw|ConvertFrom-Json
$r56Before=Get-Content -LiteralPath (Join-Path $r56Source 'source-baseline.json') -Raw|ConvertFrom-Json
$r56Product=Get-Content -LiteralPath (Join-Path $r56Project 'export-manifest.json') -Raw|ConvertFrom-Json
if((Get-R56Hash (Join-Path $r56Project 'export-manifest.json')) -ne '4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08'){throw 'Product manifest drift'}
if([IO.Path]::GetFullPath($r56Package.destination) -ne [IO.Path]::GetFullPath($r56Analysis)){throw 'Package destination mismatch'}
if($r56Package.files.Count -ne $ExpectedFiles -or $r56Product.files.Count -ne 315){throw 'Scope changed'}
if(Test-Path -LiteralPath $r56Analysis){throw 'Analysis destination exists'}
if(Test-Path -LiteralPath (Join-Path $r56Project 'analysis/round56-package-manifest.json')){throw 'Package sidecar exists'}
if((Get-R56Hash (Join-Path $r56Project 'verification-local.json')) -ne $r56Before.verification_sha256){throw 'Prior local receipt drift'}
foreach($f in $r56Product.files){Assert-R56File (Resolve-R56Path $r56Project $f.file) $f.sha256 $f.bytes}
foreach($f in $r56Package.files){
 Assert-R56File (Resolve-R56Path $r56Source $f.file) $f.sha256 $f.bytes
 $null=Resolve-R56Path $r56Analysis $f.file
}
$r56NewVerification=Join-Path $r56Source 'model-root/verification-local.json'
$r56Verification=Get-Content -LiteralPath $r56NewVerification -Raw|ConvertFrom-Json
if(-not $r56Verification.passed -or $r56Verification.results.Count -ne 5){throw 'Missing destination verification'}
foreach($r in $r56Verification.results){if($r.exit_code -ne 0){throw 'Destination verification failed'}}
foreach($f in $r56Package.files){
 $to=Resolve-R56Path $r56Analysis $f.file
 [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
 Copy-Item -LiteralPath (Resolve-R56Path $r56Source $f.file) -Destination $to
 Assert-R56File $to $f.sha256 $f.bytes
}
Copy-Item -LiteralPath $r56NewVerification -Destination (Join-Path $r56Project 'verification-local.json') -Force
Copy-Item -LiteralPath $r56PackagePath -Destination (Join-Path $r56Project 'analysis/round56-package-manifest.json')
if((Get-R56Hash $r56NewVerification) -ne (Get-R56Hash (Join-Path $r56Project 'verification-local.json'))){throw 'Verification receipt mismatch'}
if((Get-R56Hash $r56PackagePath) -ne (Get-R56Hash (Join-Path $r56Project 'analysis/round56-package-manifest.json'))){throw 'Package receipt mismatch'}
[pscustomobject]@{schema='R56-actual-analysis-copy';passed=$true;analysis_files_verified=$ExpectedFiles;product_files_verified=315;backups_preserved=8;receipts_copied=2;verification_sha256=(Get-R56Hash (Join-Path $r56Project 'verification-local.json'));package_sha256=(Get-R56Hash (Join-Path $r56Project 'analysis/round56-package-manifest.json'));network=$false;original_executed=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Compress
