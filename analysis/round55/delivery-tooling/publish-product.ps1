$ErrorActionPreference='Stop'
$r55Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r55Round=Join-Path $r55Workspace 'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
$r55Stage=Join-Path $r55Round 'model-root'
$r55Destination='C:\Users\locky\Documents\projects\re-tsl9'
function Hash-R55([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Path-R55([string]$root,[string]$rel){
 if([IO.Path]::IsPathRooted($rel)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$p
 while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $p
}
if((Hash-R55 (Join-Path $r55Destination 'export-manifest.json')) -ne 'bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772'){throw 'Prior destination manifest drift'}
if((Hash-R55 (Join-Path $r55Destination 'verification-local.json')) -ne '113301b4659372b336ca3bdcdf8900cca6dfbcf8ea1c7fea9b518ab9af3f57d1'){throw 'Prior verification drift'}
$prior=Get-Content -LiteralPath (Join-Path $r55Destination 'export-manifest.json') -Raw|ConvertFrom-Json
foreach($f in $prior.files){if((Hash-R55 (Path-R55 $r55Destination $f.file)) -ne $f.sha256){throw ('Prior file drift: '+$f.file)}}
$backup=Join-Path $r55Round 'prior-product'
foreach($name in @('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_ble_services.c','experiments/tsl9-contract-model/verify-target-ble-services-native.ps1')){
 if((Hash-R55 (Path-R55 $backup $name)) -ne (Hash-R55 (Path-R55 $r55Destination $name))){throw 'Backup mismatch'}
}
$manifest=Get-Content -LiteralPath (Join-Path $r55Stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.files.Count -ne 310 -or $manifest.source_model_inputs -ne 221){throw 'Product scope'}
foreach($f in $manifest.files){$src=Path-R55 $r55Stage $f.file;if((Get-Item -LiteralPath $src).Length -ne $f.bytes -or (Hash-R55 $src) -ne $f.sha256){throw 'Stage member drift'}}
$changed=@()
foreach($f in $manifest.files){
 $src=Path-R55 $r55Stage $f.file;$dst=Path-R55 $r55Destination $f.file
 if(-not(Test-Path -LiteralPath $dst) -or (Hash-R55 $dst) -ne $f.sha256){
  [IO.Directory]::CreateDirectory((Split-Path -Parent $dst))|Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $changed+=@($f.file)
 }
 if((Hash-R55 $dst) -ne $f.sha256){throw 'Destination member mismatch'}
}
Copy-Item -LiteralPath (Join-Path $r55Stage 'export-manifest.json') -Destination (Join-Path $r55Destination 'export-manifest.json')
if((Hash-R55 (Join-Path $r55Destination 'export-manifest.json')) -ne (Hash-R55 (Join-Path $r55Stage 'export-manifest.json'))){throw 'Manifest copy mismatch'}
[pscustomobject]@{passed=$true;root=$r55Destination;product_files=310;source_model_inputs=221;preserved_backups=8;changed=$changed;manifest_sha256=(Hash-R55 (Join-Path $r55Destination 'export-manifest.json'));network=$false;target_executed=$false}|ConvertTo-Json -Depth 4 -Compress

