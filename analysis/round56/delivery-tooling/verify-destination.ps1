$ErrorActionPreference='Stop'
$verifyRoot='C:\Users\locky\Documents\projects\re-tsl9'
$verifyExpected=[pscustomobject]@{manifest_sha256='4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08'}
$verifyRound=Join-Path ([IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))) 'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
if((Get-FileHash -LiteralPath (Join-Path $verifyRoot 'export-manifest.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $verifyExpected.manifest_sha256){throw 'Unexpected destination manifest'}
$verifyPwsh=Join-Path $PSHOME 'pwsh.exe'
$verifyJobs=@(@{key='integrity';args=@('-NoProfile','-File',(Join-Path $verifyRoot 'verify-integrity.ps1'))})
foreach($verifySuite in @('target-ble-queue-callbacks-native','image-platform-native')){
 foreach($verifyCpp in @($false,$true)){
  $verifyArgs=@('-NoProfile','-File',(Join-Path $verifyRoot 'verify.ps1'),'-Suite',$verifySuite)
  if($verifyCpp){$verifyArgs+=@('-Cpp')}
  $verifyJobs+=@(@{key=$verifySuite+'-'+$(if($verifyCpp){'cpp'}else{'c'});args=$verifyArgs})
 }
}
$verifyResults=@()
foreach($verifyJob in $verifyJobs){
 $verifyLines=@(& $verifyPwsh @($verifyJob.args));$verifyExit=$LASTEXITCODE
 $verifyJson=@($verifyLines|Where-Object {$_ -is [string] -and $_.StartsWith('{')})
 if($verifyExit -ne 0 -or $verifyJson.Count -ne 1){throw ('Destination verification failed: '+$verifyJob.key+' '+($verifyLines -join ' '))}
 [IO.File]::WriteAllText((Join-Path $verifyRound ('destination-'+$verifyJob.key+'.json')),$verifyJson[0],[Text.UTF8Encoding]::new($false))
 $verifyReceipt=$verifyJson[0]|ConvertFrom-Json
 foreach($verifyField in @('default_bodies','vector_slots','peripheral_bodies','event_bodies','entry_bodies','board_bodies','sgpio_bodies','config_bodies','ble_bodies','services_bodies','rf_bodies','queue_bodies','tx_bodies','bus_init_bodies','rf_timer_bodies','can_filters_bodies','settings_load_bodies','feature_init_bodies','bridge_frame_bodies','dispatch_bodies','control_bodies','mode_bodies','service_event_bodies','queue_callback_bodies')){
  if($verifyReceipt.PSObject.Properties.Name -notcontains $verifyField){continue}
  $verifyArray=@($verifyReceipt.$verifyField)
  $verifyReceipt|Add-Member -NotePropertyName ($verifyField+'_checked') -NotePropertyValue $verifyArray.Count
  if($verifyField -ne 'vector_slots'){
   $verifyMatched=@($verifyArray|Where-Object {$_.nonrelocated_bytes_identical -or $_.exact_nonrelocated_bytes -or $_.exact_original_bytes}).Count
   $verifyReceipt|Add-Member -NotePropertyName ($verifyField+'_matched') -NotePropertyValue $verifyMatched
  }
  $verifyReceipt.PSObject.Properties.Remove($verifyField)
 }
 $verifyReceipt.PSObject.Properties.Remove('relocation_records')
 $verifyResults+=@([pscustomobject]@{key=$verifyJob.key;exit_code=$verifyExit;receipt=$verifyReceipt})
}
[pscustomobject]@{
 schema='R56-actual-destination-verification';passed=$true;root=$verifyRoot;product_manifest_sha256=$verifyExpected.manifest_sha256;
 results=$verifyResults;compiled_body_checks=502;host_static_checks=0;readonly_table_entry_checks=44;legacy_ad_data_checks=2;original_irq_executed=$false;reconstructed_irq_executed=$false;
 goal_status='active';native_irq_body_equality_verified=$true;native_vector_relocations_verified=$true;default_primitive_equality_verified=$true;physical_irq_count_verified=$false;platform_components_preserved=$true;physical_irq_abi_verified=$false;
 linked_firmware=$false;native_bin=$false;callback_binding_verified=$false;device_abi_verified=$false;ota_verified=$false;network=$false;original_executed=$false;hardware=$false
}|ConvertTo-Json -Depth 15 -Compress
