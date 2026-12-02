$ErrorActionPreference='Stop'
$taskOwn=$PSScriptRoot
$taskVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $taskVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $taskVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$taskVersion=(Get-Content -Raw -LiteralPath (Join-Path $taskVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt')).Trim()
$taskCompiler=Join-Path $taskVs ('VC/Tools/MSVC/'+$taskVersion+'/bin/Hostx64/x64/cl.exe')
$taskRoot=(Resolve-Path (Join-Path $taskOwn '../../../..')).Path
$taskBoot=Join-Path $taskRoot 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin'
$taskRuntime=Join-Path $taskRoot 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
$taskProduct='C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json'
$taskFixture=Join-Path $taskOwn 'test_reset_layout_independent.c'
$taskFiles=@($taskBoot,$taskRuntime,$taskProduct,$taskCompiler,$taskFixture,$PSCommandPath)
foreach($taskPhase in @('host-red','host-green')){
 $taskManifest=Join-Path $taskOwn ($taskPhase+'-baseline-manifest.json')
 $taskFiles+=$taskManifest
 $taskM=Get-Content -Raw -LiteralPath $taskManifest|ConvertFrom-Json
 foreach($taskRecord in $taskM.files){if((Get-FileHash -LiteralPath $taskRecord.copy -Algorithm SHA256).Hash.ToLower() -ne $taskRecord.sha256){throw 'Snapshot changed'};$taskFiles+=$taskRecord.copy}
}
$taskBefore=@{};foreach($taskFile in $taskFiles){$taskBefore[$taskFile]=(Get-FileHash -LiteralPath $taskFile -Algorithm SHA256).Hash.ToLower()}
if($taskBefore[$taskBoot] -ne '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb' -or $taskBefore[$taskRuntime] -ne '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'){throw 'Carrier identity changed'}
$taskRuns=@()
foreach($taskPhase in @('host-red','host-green')){foreach($taskLang in @('c','cpp')){
 $taskSrc=Join-Path $taskOwn ($taskPhase+'-baseline/src')
 $taskBuild=Join-Path $taskOwn ('native-'+$taskPhase+'-'+$taskLang+'-'+[Guid]::NewGuid().ToString('N'))
 [IO.Directory]::CreateDirectory($taskBuild)|Out-Null
 $taskExe=Join-Path $taskBuild 'independent-layout.exe'
 $taskFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+$taskSrc),('/Fo'+$taskBuild+'\'))
 $taskFlags+=if($taskLang -eq 'c'){@('/TC','/std:c11')}else{@('/TP','/std:c++17')}
 $taskC=Join-Path $taskSrc 'runtime_memory_layout.c'
 $taskCompile=@(& $taskCompiler @taskFlags $taskC $taskFixture ('/Fe'+$taskExe) /link /INCREMENTAL:NO)
 if($LASTEXITCODE -ne 0){throw ('Host fixture compile failed: '+($taskCompile -join ' '))}
 # This executable is the authored static parser test, never firmware or an emulator.
 $taskLines=@(& $taskExe $taskBoot $taskRuntime);$taskExit=$LASTEXITCODE
 $taskSummary=@($taskLines|Where-Object{$_ -like 'INDEPENDENT_RESET_RESULT *'})
 if($taskSummary.Count -ne 1){throw 'Missing host checker summary'}
 $taskResult=$taskSummary[0].Substring('INDEPENDENT_RESET_RESULT '.Length)|ConvertFrom-Json
 if(($taskPhase -eq 'host-red' -and ($taskExit -ne 1 -or $taskResult.failures -eq 0)) -or ($taskPhase -eq 'host-green' -and ($taskExit -ne 0 -or $taskResult.failures -ne 0))){throw ('Unexpected fixture result: '+($taskLines -join ' '))}
 $taskArtifacts=@(Get-ChildItem -LiteralPath $taskBuild -File|ForEach-Object{[pscustomobject]@{path=$_.FullName;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()}})
 $taskRuns+=[pscustomobject]@{phase=$taskPhase;language=$taskLang;actual_exit=$taskExit;result=$taskResult;compile_command=@($taskCompiler)+$taskFlags+@($taskC,$taskFixture,('/Fe'+$taskExe),'/link','/INCREMENTAL:NO');execute_authored_host_checker=@($taskExe,$taskBoot,$taskRuntime);artifacts=$taskArtifacts;failure_examples=@($taskLines|Where-Object{$_ -like 'FAIL*'}|Select-Object -First 12)}
}}
foreach($taskFile in $taskBefore.Keys){if((Get-FileHash -LiteralPath $taskFile -Algorithm SHA256).Hash.ToLower() -ne $taskBefore[$taskFile]){throw 'Input changed during host audit'}}
$taskP=Get-Content -Raw -LiteralPath $taskProduct|ConvertFrom-Json
[pscustomobject]@{schema='R51-independent-BOOT-host-recognizer-fixtures';passed=$true;source_sha256=$taskBefore;unchanged=$true;runs=$taskRuns;independent_fixture_used_parent_test_as_oracle=$false;only_binary_spans_read='BOOT2BD8..2C6C and Runtime183FE..18492';initialized_data_or_table_contents_read=$false;product_baseline=[pscustomobject]@{round=$taskP.round;files=$taskP.files.Count;sha256=$taskBefore[$taskProduct]};original_executed=$false;reconstructed_target_executed=$false;host_static_checker_executed=$true;emulated=$false;network=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Depth 9 -Compress
