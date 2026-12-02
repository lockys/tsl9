$ErrorActionPreference='Stop'
$r52Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r52Round=Join-Path $r52Workspace 'apk-analysis/tsl9-function-hardware/fifty-second-round'
$r52Stage=Join-Path $r52Round 'model-root'
$r52Destination='C:\Users\locky\Documents\projects\re-tsl9'
function Hash-R52([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Path-R52([string]$root,[string]$rel){
 if([IO.Path]::IsPathRooted($rel)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$p
 while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $p
}
if((Hash-R52 (Join-Path $r52Destination 'export-manifest.json')) -ne '89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50'){throw 'Prior destination manifest drift'}
if((Hash-R52 (Join-Path $r52Destination 'verification-local.json')) -ne '8f77fc839fccfcb55262959691812f716dd3722339ed756d72f21f1f1d71d8c8'){throw 'Prior verification drift'}
$prior=Get-Content -LiteralPath (Join-Path $r52Destination 'export-manifest.json') -Raw|ConvertFrom-Json
foreach($f in $prior.files){if((Hash-R52 (Path-R52 $r52Destination $f.file)) -ne $f.sha256){throw ('Prior file drift: '+$f.file)}}
$backup=Join-Path $r52Round 'prior-product'
foreach($name in @('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_can_transmit.c','experiments/tsl9-contract-model/verify-target-can-transmit-native.ps1')){
 if((Hash-R52 (Path-R52 $backup $name)) -ne (Hash-R52 (Path-R52 $r52Destination $name))){throw 'Backup mismatch'}
}
$manifest=Get-Content -LiteralPath (Join-Path $r52Stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.files.Count -ne 295 -or $manifest.source_model_inputs -ne 212){throw 'Product scope'}
foreach($f in $manifest.files){$src=Path-R52 $r52Stage $f.file;if((Get-Item -LiteralPath $src).Length -ne $f.bytes -or (Hash-R52 $src) -ne $f.sha256){throw 'Stage member drift'}}
$changed=@()
foreach($f in $manifest.files){
 $src=Path-R52 $r52Stage $f.file;$dst=Path-R52 $r52Destination $f.file
 if(-not(Test-Path -LiteralPath $dst) -or (Hash-R52 $dst) -ne $f.sha256){
  [IO.Directory]::CreateDirectory((Split-Path -Parent $dst))|Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $changed+=@($f.file)
 }
 if((Hash-R52 $dst) -ne $f.sha256){throw 'Destination member mismatch'}
}
Copy-Item -LiteralPath (Join-Path $r52Stage 'export-manifest.json') -Destination (Join-Path $r52Destination 'export-manifest.json')
if((Hash-R52 (Join-Path $r52Destination 'export-manifest.json')) -ne (Hash-R52 (Join-Path $r52Stage 'export-manifest.json'))){throw 'Manifest copy mismatch'}
[pscustomobject]@{passed=$true;root=$r52Destination;product_files=295;source_model_inputs=212;preserved_backups=8;changed=$changed;manifest_sha256=(Hash-R52 (Join-Path $r52Destination 'export-manifest.json'));network=$false;target_executed=$false}|ConvertTo-Json -Depth 4 -Compress
