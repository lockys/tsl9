$ErrorActionPreference='Stop'
$r54Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r54Round=Join-Path $r54Workspace 'apk-analysis/tsl9-function-hardware/fifty-fourth-round'
$r54Stage=Join-Path $r54Round 'model-root'
$r54Destination='C:\Users\locky\Documents\projects\re-tsl9'
function Hash-R54([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Path-R54([string]$root,[string]$rel){
 if([IO.Path]::IsPathRooted($rel)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$p
 while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $p
}
if((Hash-R54 (Join-Path $r54Destination 'export-manifest.json')) -ne '41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac'){throw 'Prior destination manifest drift'}
if((Hash-R54 (Join-Path $r54Destination 'verification-local.json')) -ne '7f6743c11927378952de9add555f38541a1fda7f5e364fc4f19800f040eb2a7b'){throw 'Prior verification drift'}
$prior=Get-Content -LiteralPath (Join-Path $r54Destination 'export-manifest.json') -Raw|ConvertFrom-Json
foreach($f in $prior.files){if((Hash-R54 (Path-R54 $r54Destination $f.file)) -ne $f.sha256){throw ('Prior file drift: '+$f.file)}}
$backup=Join-Path $r54Round 'prior-product'
foreach($name in @('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_feature_init.c','experiments/tsl9-contract-model/verify-target-feature-init-native.ps1','experiments/tsl9-contract-model/src/target_can_filters.c','experiments/tsl9-contract-model/verify-target-can-filters-native.ps1','experiments/tsl9-contract-model/src/target_scheduler_gpio.c','experiments/tsl9-contract-model/verify-target-scheduler-gpio-native.ps1','experiments/tsl9-contract-model/src/target_dispatch_control.c','experiments/tsl9-contract-model/verify-target-dispatch-control-native.ps1')){
 if((Hash-R54 (Path-R54 $backup $name)) -ne (Hash-R54 (Path-R54 $r54Destination $name))){throw 'Backup mismatch'}
}
$manifest=Get-Content -LiteralPath (Join-Path $r54Stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.files.Count -ne 305 -or $manifest.source_model_inputs -ne 218){throw 'Product scope'}
foreach($f in $manifest.files){$src=Path-R54 $r54Stage $f.file;if((Get-Item -LiteralPath $src).Length -ne $f.bytes -or (Hash-R54 $src) -ne $f.sha256){throw 'Stage member drift'}}
$changed=@()
foreach($f in $manifest.files){
 $src=Path-R54 $r54Stage $f.file;$dst=Path-R54 $r54Destination $f.file
 if(-not(Test-Path -LiteralPath $dst) -or (Hash-R54 $dst) -ne $f.sha256){
  [IO.Directory]::CreateDirectory((Split-Path -Parent $dst))|Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $changed+=@($f.file)
 }
 if((Hash-R54 $dst) -ne $f.sha256){throw 'Destination member mismatch'}
}
Copy-Item -LiteralPath (Join-Path $r54Stage 'export-manifest.json') -Destination (Join-Path $r54Destination 'export-manifest.json')
if((Hash-R54 (Join-Path $r54Destination 'export-manifest.json')) -ne (Hash-R54 (Join-Path $r54Stage 'export-manifest.json'))){throw 'Manifest copy mismatch'}
[pscustomobject]@{passed=$true;root=$r54Destination;product_files=305;source_model_inputs=218;preserved_backups=14;changed=$changed;manifest_sha256=(Hash-R54 (Join-Path $r54Destination 'export-manifest.json'));network=$false;target_executed=$false}|ConvertTo-Json -Depth 4 -Compress

