param([ValidateSet('candidate','commit')][string]$Phase='candidate')
$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$round=Join-Path $workspace 'apk-analysis/tsl9-function-hardware/seventy-ninth-round'
$stage=Join-Path $round 'model-root';$prior=Join-Path $round 'prior-product'
$destination=[IO.Path]::GetFullPath('C:/Users/locky/Documents/projects/re-tsl9')
$prefix='experiments/tsl9-lookup-domain-closure/'
$changed=@('README.md',($prefix+'README.md'),($prefix+'audit-native.py'),($prefix+'layout/closure.json'),($prefix+'layout/coalesce-ro.ld'),($prefix+'layout/runtime-known-memory.ld'),($prefix+'src/target_lookup_domain_closure.c'),($prefix+'verify-native.ps1'))
$added=@(($prefix+'layout/callback-native-plan.json'),($prefix+'src/target_callback_native_r79.c'),($prefix+'src/target_callback_native_r79.h'),($prefix+'src/target_callback_tables_r79.c'),($prefix+'src/target_callback_tables_r79.h'))
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Member-Path([string]$root,[string]$relative){
 if([IO.Path]::IsPathRooted($relative)){throw 'Absolute member'}
 $path=[IO.Path]::GetFullPath((Join-Path $root $relative))
 if(-not $path.StartsWith($root.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Escaping member'}
 return $path
}
function Copy-Exact([string]$source,[string]$target,[bool]$replace=$false){
 if(Test-Path -LiteralPath $target){if((Hash $source) -eq (Hash $target)){return};if(-not $replace){throw ('Existing different file '+$target)}}
 [IO.Directory]::CreateDirectory((Split-Path -Parent $target))|Out-Null
 Copy-Item -LiteralPath $source -Destination $target
 if((Hash $source) -ne (Hash $target)){throw 'Copy drift'}
}
$old=Get-Content -LiteralPath (Join-Path $prior 'export-manifest.json') -Raw|ConvertFrom-Json
if($old.round -ne 78 -or $old.files.Count -ne 442 -or (Hash (Join-Path $prior 'export-manifest.json')) -ne '5e69f96123849b04341fa60a14b6068a14edc27ee702448a82f6056b0f1db3f7'){throw 'R78 baseline changed'}
if((Hash (Join-Path $destination 'export-manifest.json')) -ne (Hash (Join-Path $prior 'export-manifest.json'))){throw 'Destination manifest drift'}
if($Phase -eq 'candidate'){
 foreach($f in $old.files){if((Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw ('Old member drift '+$f.file)}}
 $reviewPath=Join-Path $round 'independent-native-migration-review/final-audit.json'
 if((Hash $reviewPath) -ne '0deaec358f3fd5cb5110236b129617c5b001c83df999bf935554673d79e92dc9'){throw 'Independent review identity drift'}
 $review=Get-Content -LiteralPath $reviewPath -Raw|ConvertFrom-Json
 if(-not $review.passed -or -not $review.sealed -or $review.findings.Count -ne 0 -or $review.target_ready){throw 'Independent review incomplete'}
 foreach($name in ($changed+@('export-manifest.json','verification-r78.json'))){
  $source=Member-Path $prior $name;$backup='evidence/round78-preimage/'+$name
  Copy-Exact $source (Member-Path $stage $backup)
  Copy-Exact $source (Member-Path $destination $backup)
 }
 foreach($name in ($changed|Where-Object {$_ -ne 'README.md'})){
  Copy-Exact (Member-Path $stage $name) (Member-Path $destination $name) $true
 }
 foreach($name in $added){Copy-Exact (Member-Path $stage $name) (Member-Path $destination $name)}
 [pscustomobject]@{passed=$true;phase=$Phase;changed_sources=7;new_sources=5;backups=10;root_manifest_committed=$false;network=$false}|ConvertTo-Json -Compress
 exit 0
}
$verification=Get-Content -LiteralPath (Join-Path $stage 'verification-r79.json') -Raw|ConvertFrom-Json
if(-not $verification.passed -or $verification.native_bin -or $verification.actual_destination_languages.Count -ne 2){throw 'Actual destination verification missing'}
foreach($language in $verification.actual_destination_languages){
 foreach($kind in @('producer','audit')){if((Hash $language.$kind) -ne $language.($kind+'_sha256')){throw 'Receipt drift'}}
 $producer=Get-Content -LiteralPath $language.producer -Raw|ConvertFrom-Json
 foreach($entry in $producer.sources.PSObject.Properties){if((Hash $entry.Name) -ne $entry.Value){throw 'Source drift'}}
 foreach($entry in $producer.objects.PSObject.Properties){if((Hash $entry.Value.path) -ne $entry.Value.sha256){throw 'Object drift'}}
}
foreach($f in $old.files){
 if($f.file -notin $changed -and (Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw 'Unchanged member drift'}
}
$manifest=Get-Content -LiteralPath (Join-Path $stage 'export-manifest.json') -Raw|ConvertFrom-Json
if($manifest.round -ne 79 -or $manifest.files.Count -ne 458 -or $manifest.source_model_inputs -ne 288){throw 'R79 scope drift'}
foreach($f in $manifest.files){
 $path=Member-Path $stage $f.file
 if((Hash $path) -ne $f.sha256 -or (Get-Item -LiteralPath $path).Length -ne $f.bytes){throw 'Stage member drift'}
 if($f.file -notin @('README.md','verification-r79.json') -and (Hash (Member-Path $destination $f.file)) -ne $f.sha256){throw 'Destination candidate drift'}
}
foreach($name in @('README.md','verification-r79.json','export-manifest.json')){Copy-Exact (Join-Path $stage $name) (Join-Path $destination $name) $true}
$lines=@(& (Join-Path $PSHOME 'pwsh.exe') -NoProfile -File (Join-Path $destination 'verify-integrity.ps1'))
if($LASTEXITCODE){throw 'Actual destination integrity failed'}
[pscustomobject]@{passed=$true;phase=$Phase;product_files=458;model_inputs=288;backups=10;manifest_sha256=(Hash (Join-Path $destination 'export-manifest.json'));integrity=$lines;native_bin=$false;network=$false}|ConvertTo-Json -Compress
