param([switch]$Cpp,[ValidateSet('none','no-mmio','uid-stub')][string]$Countercase='none')
$ErrorActionPreference='Stop'
$compositionRoot=$PSScriptRoot
$compositionRepo=(Resolve-Path (Join-Path $compositionRoot '../../..')).Path
$compositionVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $compositionVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $compositionVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$compositionVersion=(Get-Content -LiteralPath (Join-Path $compositionVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$compositionCompiler=Join-Path $compositionVs ('VC/Tools/MSVC/'+$compositionVersion+'/bin/Hostx64/x64/cl.exe')
$compositionMode=if($Cpp){'cpp'}else{'c'}
$compositionBuild=Join-Path $compositionRoot ('build/'+$Countercase+'-'+[Guid]::NewGuid().ToString('N')+'-'+$compositionMode)
New-Item -ItemType Directory -Path $compositionBuild | Out-Null
$compositionNames=@('experiments/tsl9-boot2580-command-adapter/src/boot_command.c','experiments/tsl9-boot2580-command-adapter/src/boot_command.h','experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c','experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.h','experiments/tsl9-boot2580-uid-helper/src/uid_helper.c','experiments/tsl9-boot2580-uid-helper/src/uid_helper.h','experiments/tsl9-resident-copy-reference/src/reference_copy.c','experiments/tsl9-resident-copy-reference/src/reference_copy.h','experiments/tsl9-contract-model/src/flash_page.c','experiments/tsl9-contract-model/src/flash_page.h','experiments/tsl9-contract-model/src/feature.h','apk-analysis/tsl9-resident-copy-reference-2026-10-21/composition/test-composition.c','apk-analysis/tsl9-resident-copy-reference-2026-10-21/composition/verify.ps1')
$compositionPins=@{}
foreach($compositionName in $compositionNames){$compositionPins[$compositionName]=(Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()}
$compositionTest=Join-Path $compositionRoot 'test-composition.c'
$compositionRP=Join-Path $compositionRepo $compositionNames[6]
$compositionMutant=$null
if($Countercase -eq 'uid-stub'){
 $compositionText=Get-Content -LiteralPath $compositionTest -Raw
 $compositionNeedle='return rp_uid_copy(&f.rp,m,q,out);'
 if(($compositionText.Split($compositionNeedle).Count-1) -ne 1){throw 'Unique UID stub source'}
 $compositionTest=Join-Path $compositionBuild 'uid-stub.c'
 $compositionText.Replace($compositionNeedle,'out->value=0;out->known=UINT32_MAX;return BC_RETURNED;') | Set-Content -LiteralPath $compositionTest
 $compositionMutant=$compositionTest
}
if($Countercase -eq 'no-mmio'){
 $compositionText=Get-Content -LiteralPath $compositionRP -Raw
 $compositionStart=$compositionText.IndexOf('    q=request(m,RP_READ32,0x20000336);')
 $compositionEnd=$compositionText.IndexOf('    /* Source guards come AFTER', $compositionStart)
 if($compositionStart -lt 0 -or $compositionEnd -lt $compositionStart){throw 'MMIO prelude mutation source'}
 $compositionText=$compositionText.Remove($compositionStart,$compositionEnd-$compositionStart)
 $compositionStart=$compositionText.IndexOf('    rp_request q=request(m,RP_WRITE32,0x2000034e);')
 $compositionEnd=$compositionText.IndexOf('    q=request(m,RP_RETURN,0x20000352);',$compositionStart)
 if($compositionStart -lt 0 -or $compositionEnd -lt $compositionStart){throw 'MMIO restore mutation source'}
 $compositionText=$compositionText.Remove($compositionStart,$compositionEnd-$compositionStart).Insert($compositionStart,"    rp_request q;`n")
 $compositionRP=Join-Path $compositionBuild 'no-mmio-reference.c'
 $compositionText | Set-Content -LiteralPath $compositionRP
 $compositionMutant=$compositionRP
}
$compositionSources=@((Join-Path $compositionRepo $compositionNames[0]),(Join-Path $compositionRepo $compositionNames[2]),(Join-Path $compositionRepo $compositionNames[4]),$compositionRP,(Join-Path $compositionRepo $compositionNames[8]),$compositionTest)
$compositionFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $compositionRepo 'experiments/tsl9-boot2580-command-adapter/src')),('/I'+(Join-Path $compositionRepo 'experiments/tsl9-boot2580-uid-helper/src')),('/I'+(Join-Path $compositionRepo 'experiments/tsl9-resident-copy-reference/src')),('/I'+(Join-Path $compositionRepo 'experiments/tsl9-contract-model/src')),('/Fo'+$compositionBuild+'/'))
$compositionFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$compositionExe=Join-Path $compositionBuild 'host-composition.exe'
& $compositionCompiler @compositionFlags @compositionSources ('/Fe'+$compositionExe) /link /INCREMENTAL:NO 2>&1 | Set-Content -LiteralPath (Join-Path $compositionBuild 'compiler.log')
if($LASTEXITCODE -ne 0){throw ('Compilation must succeed: '+$compositionBuild)}
$compositionOutput= & $compositionExe 2>&1
$compositionExit=$LASTEXITCODE
$compositionOutput | Set-Content -LiteralPath (Join-Path $compositionBuild 'test-result.log')
if($Countercase -eq 'none'){
 if($compositionExit -ne 0){throw ('Composition failed: '+$compositionBuild)}
 $compositionResult=$compositionOutput | ConvertFrom-Json
 if(!$compositionResult.passed){throw 'Missing pass'}
}else{
 $compositionExpected=if($Countercase -eq 'uid-stub'){"uid\('S'\)==BC_RETURNED"}else{'f.phase==3'}
 if($compositionExit -ne 1 -or ($compositionOutput -join "`n") -notmatch $compositionExpected){throw ('Actual countercase missed gate: '+$compositionBuild)}
 $compositionResult=@{rejected=$true;actual_exit_code=$compositionExit;rejection=($compositionOutput -join "`n");mutation=$Countercase;mutant_sha256=(Get-FileHash -LiteralPath $compositionMutant -Algorithm SHA256).Hash.ToLowerInvariant()}
}
foreach($compositionName in $compositionNames){if($compositionPins[$compositionName] -ne (Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()){throw ('Source changed: '+$compositionName)}}
$compositionReceipt=@{schema='WCH-RP-UB-BC-FP-host-composition-v1';passed=$true;mode=$compositionMode;countercase=$Countercase;source_sha256=$compositionPins;compiler=$compositionCompiler;compiler_sha256=(Get-FileHash -LiteralPath $compositionCompiler -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $compositionExe -Algorithm SHA256).Hash.ToLowerInvariant();result=$compositionResult;target_execution=$false;hardware=$false;actual_UID_used=$false;UID_packet_created=$false}
$compositionReceipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $compositionBuild 'verification.json')
Write-Output ($compositionReceipt | ConvertTo-Json -Depth 12 -Compress)
Write-Output ('RECEIPT '+(Join-Path $compositionBuild 'verification.json'))
