$ErrorActionPreference='Stop'
$r56Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r56Round=Join-Path $r56Workspace 'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
$r56Stage=Join-Path $r56Round 'model-root'
$r56Destination='C:\Users\locky\Documents\projects\re-tsl9'
function Hash-R56([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Path-R56([string]$root,[string]$rel){
 if([IO.Path]::IsPathRooted($rel)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$p
 while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $p
}
if((Hash-R56 (Join-Path $r56Destination 'export-manifest.json')) -ne '1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5'){throw 'Prior destination manifest drift'}
if((Hash-R56 (Join-Path $r56Destination 'verification-local.json')) -ne 'f43cc57ba317264d1b04c9c1d48a5525131b97e876599eeb7083057274f90ba2'){throw 'Prior verification drift'}
$prior=Get-Content -LiteralPath (Join-Path $r56Destination 'export-manifest.json') -Raw|ConvertFrom-Json
foreach($f in $prior.files){if((Hash-R56 (Path-R56 $r56Destination $f.file)) -ne $f.sha256){throw ('Prior file drift: '+$f.file)}}
$backup=Join-Path $r56Round 'prior-product'
foreach($name in @('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_bridge_frame.c','experiments/tsl9-contract-model/verify-target-bridge-frame-native.ps1')){
 if((Hash-R56 (Path-R56 $backup $name)) -ne (Hash-R56 (Path-R56 $r56Destination $name))){throw 'Backup mismatch'}
}
$manifest=Get-Content -LiteralPath (Join-Path $r56Stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.files.Count -ne 315 -or $manifest.source_model_inputs -ne 224){throw 'Product scope'}
foreach($f in $manifest.files){$src=Path-R56 $r56Stage $f.file;if((Get-Item -LiteralPath $src).Length -ne $f.bytes -or (Hash-R56 $src) -ne $f.sha256){throw 'Stage member drift'}}
$changed=@()
foreach($f in $manifest.files){
 $src=Path-R56 $r56Stage $f.file;$dst=Path-R56 $r56Destination $f.file
 if(-not(Test-Path -LiteralPath $dst) -or (Hash-R56 $dst) -ne $f.sha256){
  [IO.Directory]::CreateDirectory((Split-Path -Parent $dst))|Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $changed+=@($f.file)
 }
 if((Hash-R56 $dst) -ne $f.sha256){throw 'Destination member mismatch'}
}
Copy-Item -LiteralPath (Join-Path $r56Stage 'export-manifest.json') -Destination (Join-Path $r56Destination 'export-manifest.json')
if((Hash-R56 (Join-Path $r56Destination 'export-manifest.json')) -ne (Hash-R56 (Join-Path $r56Stage 'export-manifest.json'))){throw 'Manifest copy mismatch'}
[pscustomobject]@{passed=$true;root=$r56Destination;product_files=315;source_model_inputs=224;preserved_backups=8;changed=$changed;manifest_sha256=(Hash-R56 (Join-Path $r56Destination 'export-manifest.json'));network=$false;target_executed=$false}|ConvertTo-Json -Depth 4 -Compress
