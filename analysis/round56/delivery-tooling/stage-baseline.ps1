$ErrorActionPreference='Stop'
$r56Root='C:\Users\locky\Documents\projects\re-tsl9'
$r56Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r56Round=Join-Path $r56Workspace 'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
$r56Stage=Join-Path $r56Round 'model-root'
$r56Backup=Join-Path $r56Round 'prior-product'
function Get-R56Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Resolve-R56Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $w=$p;while($w){if(Test-Path -LiteralPath $w){if((Get-Item -LiteralPath $w -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$w=Split-Path -Parent $w}
 $p
}
if(Test-Path -LiteralPath $r56Stage){throw 'Stage already exists'}
if((Get-R56Hash (Join-Path $r56Root 'export-manifest.json')) -ne '1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5'){throw 'Prior product manifest drift'}
if((Get-R56Hash (Join-Path $r56Root 'verification-local.json')) -ne 'f43cc57ba317264d1b04c9c1d48a5525131b97e876599eeb7083057274f90ba2'){throw 'Prior verification drift'}
if((Get-R56Hash (Join-Path $r56Root 'analysis/round55-delivery.json')) -ne '82b62295ae754f0ca9528b15735f9a3d1eed341520373792e8ebd6de809bd967'){throw 'Prior delivery drift'}
$r56Manifest=Get-Content -LiteralPath (Join-Path $r56Root 'export-manifest.json') -Raw|ConvertFrom-Json
if($r56Manifest.files.Count -ne 310 -or $r56Manifest.source_model_inputs -ne 221){throw 'Prior scope'}
foreach($f in $r56Manifest.files){$p=Resolve-R56Path $r56Root $f.file;if((Get-Item -LiteralPath $p).Length -ne $f.bytes -or (Get-R56Hash $p) -ne $f.sha256){throw ('Prior member drift: '+$f.file)}}
$r56BackupNames=@('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_bridge_frame.c','experiments/tsl9-contract-model/verify-target-bridge-frame-native.ps1')
$r56Backups=@()
foreach($name in $r56BackupNames){
 $from=Resolve-R56Path $r56Root $name;$to=Resolve-R56Path $r56Backup $name
 [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-R56Hash $to) -ne (Get-R56Hash $from)){throw 'Backup copy mismatch'}
 $r56Backups+=@([pscustomobject]@{file=$name;bytes=(Get-Item -LiteralPath $to).Length;sha256=(Get-R56Hash $to)})
}
foreach($f in $r56Manifest.files){
 $from=Resolve-R56Path $r56Root $f.file;$to=Resolve-R56Path $r56Stage $f.file
 [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
 Copy-Item -LiteralPath $from -Destination $to
 if((Get-R56Hash $to) -ne $f.sha256){throw 'Stage mismatch'}
}
foreach($name in @('export-manifest.json','verification-local.json')){
 Copy-Item -LiteralPath (Resolve-R56Path $r56Root $name) -Destination (Resolve-R56Path $r56Stage $name)
}
foreach($pair in @(@('export-manifest.json','evidence/round55-export-manifest.json'),@('verification-local.json','evidence/round55-verification-local.json'))){
 Copy-Item -LiteralPath (Resolve-R56Path $r56Root $pair[0]) -Destination (Resolve-R56Path $r56Stage $pair[1])
}
[pscustomobject]@{root=$r56Root;files=$r56Manifest.files;backups=$r56Backups;manifest_sha256=(Get-R56Hash (Join-Path $r56Root 'export-manifest.json'));verification_sha256=(Get-R56Hash (Join-Path $r56Root 'verification-local.json'));delivery_sha256=(Get-R56Hash (Join-Path $r56Root 'analysis/round55-delivery.json'))}|ConvertTo-Json -Depth 6 -Compress
