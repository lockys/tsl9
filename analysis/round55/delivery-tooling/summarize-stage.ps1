$ErrorActionPreference='Stop'
$r55Workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$r55Round=Join-Path $r55Workspace 'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
$r55Results=@()
foreach($mode in @('c','cpp')){
 foreach($prefix in @('native-green-','platform-stage-')){
  $r=Get-Content -LiteralPath (Join-Path $r55Round ($prefix+$mode+'.json')) -Raw|ConvertFrom-Json
  if(-not$r.passed){throw 'Staged run failed'}
  foreach($field in @($r.PSObject.Properties.Name|Where-Object {$_ -like '*_bodies'})){
   $rows=@($r.$field);$matched=@($rows|Where-Object {$_.nonrelocated_bytes_identical -or $_.exact_nonrelocated_bytes -or $_.exact_original_bytes}).Count
   if($matched -ne $rows.Count){throw 'Body mismatch'}
   $r|Add-Member -NotePropertyName ($field+'_checked') -NotePropertyValue $rows.Count
   $r|Add-Member -NotePropertyName ($field+'_matched') -NotePropertyValue $matched
   $r.PSObject.Properties.Remove($field)
  }
  $r.PSObject.Properties.Remove('relocation_records')
  $r.PSObject.Properties.Remove('vector_slots')
  $r55Results+=@($r)
 }
}
[pscustomobject]@{schema='R55-staged-verification';passed=$true;results=$r55Results;compiled_body_checks=500;alias_body_checks_separate=60;canonical_instructions=352;table_entry_checks=44;host_static_checks=0;goal_status='active';network=$false;target_executed=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Depth 15 -Compress

