param([switch]$Cpp,[switch]$ScalarStub)
$ErrorActionPreference='Stop'
$integrationRoot=$PSScriptRoot
$integrationRepo=(Resolve-Path (Join-Path $integrationRoot '../../..')).Path
$integrationVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $integrationVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $integrationVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$integrationVersion=(Get-Content -LiteralPath (Join-Path $integrationVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$integrationCompiler=Join-Path $integrationVs ('VC/Tools/MSVC/'+$integrationVersion+'/bin/Hostx64/x64/cl.exe')
$integrationMode=if($Cpp){'cpp'}else{'c'}
$integrationTag=if($ScalarStub){'scalar-negative'}else{'full-helper'}
$integrationBuild=Join-Path $integrationRoot ('build/'+$integrationTag+'-'+[Guid]::NewGuid().ToString('N')+'-'+$integrationMode)
New-Item -ItemType Directory -Path $integrationBuild | Out-Null
$integrationNames=@('experiments/tsl9-boot2580-command-adapter/src/boot_command.c','experiments/tsl9-boot2580-command-adapter/src/boot_command.h','experiments/tsl9-boot2580-uid-helper/src/uid_helper.c','experiments/tsl9-boot2580-uid-helper/src/uid_helper.h','apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/command-integration/test-composition.c','apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/command-integration/verify.ps1')
$integrationPins=@{}
foreach($integrationName in $integrationNames){$integrationPins[$integrationName]=(Get-FileHash -LiteralPath (Join-Path $integrationRepo $integrationName) -Algorithm SHA256).Hash.ToLowerInvariant()}
$integrationTest=Join-Path $integrationRoot 'test-composition.c'
if($ScalarStub){
 $integrationText=Get-Content -LiteralPath $integrationTest -Raw
 $integrationNeedle='case BC_IDENTITY:return ub_identity_bridge(m,q,&f.ub,out);'
 if(($integrationText.Split($integrationNeedle).Count-1) -ne 1){throw 'Unique scalar mutation source'}
 $integrationTest=Join-Path $integrationBuild 'scalar-stub-test.c'
 $integrationText.Replace($integrationNeedle,'case BC_IDENTITY:out->value=0;out->known=UINT32_MAX;return BC_RETURNED;') | Set-Content -LiteralPath $integrationTest
}
$integrationSources=@((Join-Path $integrationRepo $integrationNames[0]),(Join-Path $integrationRepo $integrationNames[2]),$integrationTest)
$integrationFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $integrationRepo 'experiments/tsl9-boot2580-command-adapter/src')),('/I'+(Join-Path $integrationRepo 'experiments/tsl9-boot2580-uid-helper/src')),('/Fo'+$integrationBuild+'/'))
$integrationFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$integrationExe=Join-Path $integrationBuild 'host-composition.exe'
& $integrationCompiler @integrationFlags @integrationSources ('/Fe'+$integrationExe) /link /INCREMENTAL:NO 2>&1 | Set-Content -LiteralPath (Join-Path $integrationBuild 'compiler.log')
if($LASTEXITCODE -ne 0){throw ('Compilation must succeed: '+$integrationBuild)}
$integrationOutput= & $integrationExe 2>&1
$integrationExit=$LASTEXITCODE
$integrationOutput | Set-Content -LiteralPath (Join-Path $integrationBuild 'test-result.log')
if($ScalarStub){
 if($integrationExit -ne 1 -or ($integrationOutput -join "`n") -notmatch 'f.ub.sp.value==B'){throw 'Expected full-helper state gate rejection'}
 $integrationResult=@{rejected=$true;actual_exit_code=$integrationExit;rejection=($integrationOutput -join "`n");mutation='BC_IDENTITY replaced by raw0 scalar stub; full helper bypassed';mutant_sha256=(Get-FileHash -LiteralPath $integrationTest -Algorithm SHA256).Hash.ToLowerInvariant()}
}else{
 if($integrationExit -ne 0){throw ('Composition failed: '+$integrationBuild)}
 $integrationResult=$integrationOutput | ConvertFrom-Json
 if(!$integrationResult.passed){throw 'Missing pass'}
}
foreach($integrationName in $integrationNames){if($integrationPins[$integrationName] -ne (Get-FileHash -LiteralPath (Join-Path $integrationRepo $integrationName) -Algorithm SHA256).Hash.ToLowerInvariant()){throw ('Source changed during run: '+$integrationName)}}
$integrationReceipt=@{schema='BOOT2580-BC-UB-host-composition-v1';passed=$true;mode=$integrationMode;scalar_stub_negative=[bool]$ScalarStub;source_sha256=$integrationPins;compiler=$integrationCompiler;compiler_sha256=(Get-FileHash -LiteralPath $integrationCompiler -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $integrationExe -Algorithm SHA256).Hash.ToLowerInvariant();result=$integrationResult;target_execution=$false;hardware=$false;actual_UID_used=$false;UID_packet_created=$false}
$integrationReceipt | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $integrationBuild 'verification.json')
Write-Output ($integrationReceipt | ConvertTo-Json -Depth 10 -Compress)
Write-Output ('RECEIPT '+(Join-Path $integrationBuild 'verification.json'))
