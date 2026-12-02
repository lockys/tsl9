$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$round=Join-Path $workspace 'apk-analysis/tsl9-function-hardware/seventy-ninth-round'
$package=Join-Path $PSScriptRoot 'analysis-package'
if(Test-Path -LiteralPath $package){throw 'Preserve existing collected package'}
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Copy-Exact([string]$source,[string]$relative){
 if([IO.Path]::IsPathRooted($relative) -or $relative.Split('/') -contains '..'){throw 'Invalid member'}
 $target=Join-Path $package $relative
 [IO.Directory]::CreateDirectory((Split-Path -Parent $target))|Out-Null
 Copy-Item -LiteralPath $source -Destination $target
 if((Hash $source) -ne (Hash $target)){throw 'Package copy drift'}
}
foreach($name in @('SCOPE.md','README.md','native-target-status.md','rea-session-status.json','native-code-capture.json','callback-provider-frontier.json','local-alias-probe.json')){Copy-Exact (Join-Path $round $name) $name}
foreach($scope in @('independent-ble-descriptor-contract','independent-d10-invariant-contract','independent-extra-pointer-contract','independent-callback-code-contract','independent-native-migration-review')){
 $source=Join-Path $round $scope
 $sealName=if($scope -eq 'independent-callback-code-contract'){'seal.json'}else{'final-audit.json'}
 $seal=Get-Content -LiteralPath (Join-Path $source $sealName) -Raw|ConvertFrom-Json
 $members=if($sealName -eq 'seal.json'){$seal.files}else{
  if(-not $seal.passed -or -not $seal.sealed -or $seal.findings.Count -ne 0 -or $seal.target_ready){throw 'Independent seal not passed'}
  $seal.members
 }
 foreach($row in $members){
  $name=if($row.file){$row.file}else{$row.path}
  if([IO.Path]::IsPathRooted($name) -or $name.Replace('\','/').Split('/') -contains '..'){throw 'Invalid sealed path'}
  $path=Join-Path $source $name
  if((Hash $path) -ne $row.sha256 -or (Get-Item -LiteralPath $path).Length -ne $row.bytes){throw 'Independent seal drift'}
  Copy-Exact $path ($scope+'/'+$name)
 }
 Copy-Exact (Join-Path $source $sealName) ($scope+'/'+$sealName)
}
$experiment=Join-Path $round 'model-root/experiments/tsl9-lookup-domain-closure'
$stageRuns=@{c='471dbf84361c4912a12914ccc6e9ea75';cpp='5b6bfa19e8b04ec6a0bed4573e6c3fab'}
foreach($mode in @('c','cpp')){
 $run=Join-Path $experiment ('build/'+$mode+'/'+$stageRuns[$mode])
 foreach($name in @('baseline-platform.json','producer.json','audit.json','strict-final-link.log')){Copy-Exact (Join-Path $run $name) ('receipts/stage-'+$mode+'/'+$name)}
}
$actual=Get-Content -LiteralPath (Join-Path $round 'model-root/verification-r79.json') -Raw|ConvertFrom-Json
foreach($language in $actual.actual_destination_languages){
 $run=Split-Path -Parent $language.producer
 foreach($name in @('baseline-platform.json','producer.json','audit.json','strict-final-link.log')){Copy-Exact (Join-Path $run $name) ('receipts/destination-'+$language.mode+'/'+$name)}
}
Copy-Exact (Join-Path $round 'model-root/verification-r79.json') 'verification-r79.json'
Copy-Exact (Join-Path $experiment 'layout/closure.json') 'native-closure-contract.json'
Copy-Exact (Join-Path $experiment 'layout/callback-native-plan.json') 'callback-native-plan.json'
Copy-Exact (Join-Path $round 'prior-product/export-manifest.json') 'baseline-product-manifest.json'
foreach($name in @('audit-delivery.py','collect-package.ps1','product-metadata.py','publish-product.ps1')){Copy-Exact (Join-Path $PSScriptRoot $name) ('delivery-tools/'+$name)}
[pscustomobject]@{passed=$true;files=@(Get-ChildItem -LiteralPath $package -File -Recurse).Count;independent_scopes=5;stage_language_runs=2;actual_destination_language_runs=2}|ConvertTo-Json -Compress
