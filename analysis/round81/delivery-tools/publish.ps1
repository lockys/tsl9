param([ValidateSet('candidate','commit','collect','package','receipt')][string]$Phase)
$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$round=Join-Path $workspace 'apk-analysis/tsl9-function-hardware/eighty-first-round'
$stage=Join-Path $round 'model-root';$prior=Join-Path $round 'prior-product'
$destination=[IO.Path]::GetFullPath('C:/Users/locky/Documents/projects/re-tsl9')
$prefix='experiments/tsl9-lookup-domain-closure/'
$changed=@('README.md')+@('README.md','audit-native.py','layout/closure.json','verify-native.ps1'|ForEach-Object {$prefix+$_})
$added=@(($prefix+'src/target_stack_address_r81.c'),($prefix+'src/target_stack_address_r81.h'))
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Member-Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute member'}
 $path=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not $path.StartsWith([IO.Path]::GetFullPath($root).TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Escaping member'}
 return $path
}
function Copy-Exact([string]$source,[string]$target,[bool]$replace=$false){
 if(Test-Path -LiteralPath $target){if((Hash $source) -eq (Hash $target)){return};if(-not $replace){throw ('Different existing file '+$target)}}
 [IO.Directory]::CreateDirectory((Split-Path -Parent $target))|Out-Null
 Copy-Item -LiteralPath $source -Destination $target
 if((Hash $source) -ne (Hash $target)){throw 'Copy identity changed'}
}
function Seal-Members([string]$path){
 $pins=@{'independent-carrier-coverage'='873febebf7e99c41c05a058fc2ac40ef3d3992eb3377feb2441d3f50695aefe8';'independent-reset-address-contract'='b8566ccb3a53e9bb3a7f225c7b17701bc3c38b88da89ac0f41f0ab36e656aa99';'independent-native-migration-review'='fc5e56fddb226a2dea93a14a14d94f843163b029eff9d2e910fd7f05cf7c282c'}
 $scope=Split-Path -Leaf (Split-Path -Parent $path)
 if(-not $pins.ContainsKey($scope) -or (Hash $path) -ne $pins[$scope]){throw 'Independent seal identity changed'}
 $s=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
 if(-not $s.passed -or -not $s.sealed -or $s.target_ready){throw 'Independent status not passed'}
 if($scope -eq 'independent-carrier-coverage'){
  if($s.finding_status -ne 'bounded-negative-not-target-completion' -or $s.forbidden_operations_performed.Count -ne 0){throw 'Carrier bounded-negative status changed'}
 }elseif($s.findings.Count -ne 0){throw 'Independent error findings'}
 return $s.members
}
if($Phase -in @('candidate','commit')){
 if((Hash (Join-Path $destination 'export-manifest.json')) -ne 'ef69e7741af8e4271250f1a24cb5c56b1fcf35005d8a29690deda2454a133e44'){throw 'Destination R80 manifest drift'}
 if((Hash (Join-Path $prior 'export-manifest.json')) -ne 'ef69e7741af8e4271250f1a24cb5c56b1fcf35005d8a29690deda2454a133e44'){throw 'R80 preimage manifest drift'}
 $old=Get-Content -LiteralPath (Join-Path $prior 'export-manifest.json') -Raw|ConvertFrom-Json
 if($old.round -ne 80 -or $old.files.Count -ne 470 -or $changed.Count -ne 5){throw 'Baseline or change scope drift'}
}
if($Phase -eq 'candidate'){
 foreach($f in $old.files){if((Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw 'Original destination member drift'}}
 foreach($f in $old.files){if((Hash (Member-Path $prior $f.file)) -ne $f.sha256 -or (Get-Item -LiteralPath (Member-Path $prior $f.file)).Length -ne $f.bytes){throw 'Original preimage member drift'}}
 $sealPath=Join-Path $round 'independent-native-migration-review/final-audit.json'
 foreach($f in (Seal-Members $sealPath)){
  $name=if($f.file){$f.file}else{$f.path};$path=Member-Path (Split-Path -Parent $sealPath) $name
  if((Hash $path) -ne $f.sha256 -or (Get-Item -LiteralPath $path).Length -ne $f.bytes){throw 'Review seal member drift'}
 }
 foreach($name in $changed+@('export-manifest.json','verification-r80.json')){
  $source=Member-Path $prior $name;$backup='evidence/round80-preimage/'+$name
  Copy-Exact $source (Member-Path $stage $backup)
  Copy-Exact $source (Member-Path $destination $backup)
 }
 foreach($name in ($changed|Where-Object {$_ -ne 'README.md'})){Copy-Exact (Member-Path $stage $name) (Member-Path $destination $name) $true}
 foreach($name in $added){Copy-Exact (Member-Path $stage $name) (Member-Path $destination $name)}
 [pscustomobject]@{passed=$true;phase=$Phase;changed_sources=4;new_sources=2;backups=7;root_manifest_committed=$false;network=$false}|ConvertTo-Json -Compress
 exit 0
}
if($Phase -eq 'commit'){
 $v=Get-Content -LiteralPath (Join-Path $stage 'verification-r81.json') -Raw|ConvertFrom-Json
 if(-not $v.passed -or $v.native_bin -or $v.actual_destination_languages.Count -ne 2){throw 'Actual destination tests absent'}
 foreach($j in $v.actual_destination_languages){
  foreach($k in @('producer','audit')){if((Hash $j.$k) -ne $j.($k+'_sha256')){throw 'Native receipt drift'}}
  $p=Get-Content -LiteralPath $j.producer -Raw|ConvertFrom-Json
  foreach($e in $p.sources.PSObject.Properties){if((Hash $e.Name) -ne $e.Value){throw 'Native source drift'}}
  foreach($e in $p.objects.PSObject.Properties){if((Hash $e.Value.path) -ne $e.Value.sha256){throw 'Native object drift'}}
 }
 foreach($f in $old.files){if($f.file -notin $changed -and (Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw 'Unchanged member drift'}}
 $m=Get-Content -LiteralPath (Join-Path $stage 'export-manifest.json') -Raw|ConvertFrom-Json
 if($m.round -ne 81 -or $m.files.Count -ne 480 -or $m.source_model_inputs -ne 292){throw 'Current product scope drift'}
 foreach($f in $m.files){
  $path=Member-Path $stage $f.file
  if((Hash $path) -ne $f.sha256 -or (Get-Item -LiteralPath $path).Length -ne $f.bytes){throw 'Stage scope changed'}
  if($f.file -notin @('README.md','verification-r81.json') -and (Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw 'Candidate member drift'}
 }
 foreach($name in @('README.md','verification-r81.json','export-manifest.json')){Copy-Exact (Join-Path $stage $name) (Join-Path $destination $name) $true}
 $lines=@(& (Join-Path $PSHOME 'pwsh.exe') -NoProfile -File (Join-Path $destination 'verify-integrity.ps1'));if($LASTEXITCODE){throw 'Destination integrity failed'}
 [pscustomobject]@{passed=$true;phase=$Phase;product_files=480;model_inputs=292;backups=7;manifest_sha256=(Hash (Join-Path $destination 'export-manifest.json'));integrity=$lines;native_bin=$false;network=$false}|ConvertTo-Json -Compress
 exit 0
}
$package=Join-Path $PSScriptRoot 'analysis-package'
if($Phase -eq 'collect'){
 if(Test-Path -LiteralPath $package){throw 'Preserve existing package collection'}
 foreach($name in @('SCOPE.md','README.md','native-target-status.md','literal-evidence.json')){Copy-Exact (Join-Path $round $name) (Join-Path $package $name)}
 foreach($scope in @('independent-carrier-coverage','independent-reset-address-contract','independent-native-migration-review')){
  $source=Join-Path $round $scope;$path=Join-Path $source 'final-audit.json'
  foreach($f in (Seal-Members $path)){
   $name=if($f.file){$f.file}else{$f.path};$member=Member-Path $source $name
   if((Hash $member) -ne $f.sha256 -or (Get-Item -LiteralPath $member).Length -ne $f.bytes){throw 'Independent member identity changed'}
   Copy-Exact $member (Member-Path $package ($scope+'/'+$name))
  }
  Copy-Exact $path (Member-Path $package ($scope+'/final-audit.json'))
 }
 foreach($location in @('stage','destination')){
  foreach($mode in @('c','cpp')){
   $j=Get-Content -LiteralPath (Join-Path $round ($location+'-native-'+$mode+'.json')) -Raw|ConvertFrom-Json
   $run=Split-Path -Parent $j.producer
   foreach($name in @('baseline-platform.json','producer.json','audit.json','strict-final-link.log')){Copy-Exact (Join-Path $run $name) (Member-Path $package ('receipts/'+$location+'-'+$mode+'/'+$name))}
  }
 }
 Copy-Exact (Join-Path $stage 'verification-r81.json') (Join-Path $package 'verification-r81.json')
 Copy-Exact (Join-Path $stage ($prefix+'layout/closure.json')) (Join-Path $package 'native-closure-contract.json')
 Copy-Exact (Join-Path $prior 'export-manifest.json') (Join-Path $package 'baseline-product-manifest.json')
 foreach($name in @('delivery.py','publish.ps1','emit-stack-literal.py')){Copy-Exact (Join-Path $PSScriptRoot $name) (Member-Path $package ('delivery-tools/'+$name))}
 [pscustomobject]@{passed=$true;analysis_files=@(Get-ChildItem -LiteralPath $package -File -Recurse).Count;independent_seals=3}|ConvertTo-Json -Compress
 exit 0
}
if($Phase -eq 'package'){
 $path=Join-Path $PSScriptRoot 'package-manifest.json';$m=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
 if($m.round -ne 81 -or -not $m.sealed -or $m.native_bin -or $m.independent_seals.Count -ne 3){throw 'Invalid package manifest'}
 foreach($f in $m.files){
  $source=Member-Path $package $f.file
  if((Hash $source) -ne $f.sha256 -or (Get-Item -LiteralPath $source).Length -ne $f.bytes){throw 'Package member drift'}
  Copy-Exact $source (Member-Path $destination ('analysis/round81/'+$f.file))
 }
 Copy-Exact $path (Join-Path $destination 'analysis/round81-package-manifest.json')
 [pscustomobject]@{passed=$true;analysis_files=$m.files.Count;manifest_sha256=(Hash $path);native_bin=$false;network=$false}|ConvertTo-Json -Compress
 exit 0
}
if($Phase -eq 'receipt'){
 $path=Join-Path $PSScriptRoot 'delivery.json';$r=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
 if(-not $r.passed -or $r.native_bin -or $r.goal_complete){throw 'Invalid receipt'}
 foreach($pair in @(@('product_manifest_sha256','export-manifest.json'),@('analysis_manifest_sha256','analysis/round81-package-manifest.json'),@('verification_sha256','verification-r81.json'))){if((Hash (Join-Path $destination $pair[1])) -ne $r.($pair[0])){throw 'Receipt identity drift'}}
 Copy-Exact $path (Join-Path $destination 'analysis/round81-delivery.json')
 [pscustomobject]@{passed=$true;delivery_sha256=(Hash $path);native_bin=$false;goal_complete=$false}|ConvertTo-Json -Compress
 exit 0
}
throw 'Phase is required'
