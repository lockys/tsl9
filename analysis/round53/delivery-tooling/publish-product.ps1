$ErrorActionPreference='Stop'
$r53Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r53Round=Join-Path $r53Workspace 'apk-analysis/tsl9-function-hardware/fifty-third-round'
$r53Stage=Join-Path $r53Round 'model-root'
$r53Destination='C:\Users\locky\Documents\projects\re-tsl9'
function Hash-R53([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Path-R53([string]$root,[string]$rel){
 if([IO.Path]::IsPathRooted($rel)){throw 'Absolute member'}
 $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(-not$p.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Path escape'}
 $walk=$p
 while($walk){if(Test-Path -LiteralPath $walk){if((Get-Item -LiteralPath $walk -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'Reparse path'}};$walk=Split-Path -Parent $walk}
 $p
}
if((Hash-R53 (Join-Path $r53Destination 'export-manifest.json')) -ne '5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125'){throw 'Prior destination manifest drift'}
if((Hash-R53 (Join-Path $r53Destination 'verification-local.json')) -ne 'ec9ef8b790d4942438fb5f1949fedcb9541764c0a056206eb585af26df5a5335'){throw 'Prior verification drift'}
$prior=Get-Content -LiteralPath (Join-Path $r53Destination 'export-manifest.json') -Raw|ConvertFrom-Json
foreach($f in $prior.files){if((Hash-R53 (Path-R53 $r53Destination $f.file)) -ne $f.sha256){throw ('Prior file drift: '+$f.file)}}
$backup=Join-Path $r53Round 'prior-product'
foreach($name in @('export-manifest.json','verification-local.json','README.md','FEATURE-COVERAGE.md','verify.ps1','experiments/tsl9-contract-model/verify-image-platform-native.ps1','experiments/tsl9-contract-model/src/target_rf_timer.c','experiments/tsl9-contract-model/verify-target-rf-timer-native.ps1')){
 if((Hash-R53 (Path-R53 $backup $name)) -ne (Hash-R53 (Path-R53 $r53Destination $name))){throw 'Backup mismatch'}
}
$manifest=Get-Content -LiteralPath (Join-Path $r53Stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.files.Count -ne 300 -or $manifest.source_model_inputs -ne 215){throw 'Product scope'}
foreach($f in $manifest.files){$src=Path-R53 $r53Stage $f.file;if((Get-Item -LiteralPath $src).Length -ne $f.bytes -or (Hash-R53 $src) -ne $f.sha256){throw 'Stage member drift'}}
$changed=@()
foreach($f in $manifest.files){
 $src=Path-R53 $r53Stage $f.file;$dst=Path-R53 $r53Destination $f.file
 if(-not(Test-Path -LiteralPath $dst) -or (Hash-R53 $dst) -ne $f.sha256){
  [IO.Directory]::CreateDirectory((Split-Path -Parent $dst))|Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $changed+=@($f.file)
 }
 if((Hash-R53 $dst) -ne $f.sha256){throw 'Destination member mismatch'}
}
Copy-Item -LiteralPath (Join-Path $r53Stage 'export-manifest.json') -Destination (Join-Path $r53Destination 'export-manifest.json')
if((Hash-R53 (Join-Path $r53Destination 'export-manifest.json')) -ne (Hash-R53 (Join-Path $r53Stage 'export-manifest.json'))){throw 'Manifest copy mismatch'}
[pscustomobject]@{passed=$true;root=$r53Destination;product_files=300;source_model_inputs=215;preserved_backups=8;changed=$changed;manifest_sha256=(Hash-R53 (Join-Path $r53Destination 'export-manifest.json'));network=$false;target_executed=$false}|ConvertTo-Json -Depth 4 -Compress
