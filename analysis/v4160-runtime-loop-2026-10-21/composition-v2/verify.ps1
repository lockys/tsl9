param([switch]$Cpp,[ValidateSet('none','bypass-admission','cached-RAM0','suffix-after-limit')][string]$Countercase='none')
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
$compositionNames=@('experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-v4160-reset-contract/src/reset_contract.h','experiments/tsl9-resident-entry-reference/src/resident_entry.c','experiments/tsl9-resident-entry-reference/src/resident_entry.h','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.c','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.h','experiments/tsl9-v4160-runtime-loop/src/runtime_loop.c','experiments/tsl9-v4160-runtime-loop/src/runtime_loop.h','apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/composition-v2/test-composition.c','apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/composition-v2/verify.ps1')
$compositionPins=@{}
foreach($compositionName in $compositionNames){$compositionPins[$compositionName]=(Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()}
$compositionInputs=@(
 @{path='exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';bytes=76800;sha256='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'},
 @{path='apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin';bytes=191078;sha256='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'},
 @{path='apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin';bytes=136;sha256='7416a8d7c1d595a759e14b05918b732a9168c6003af658359d8c3f452840b450'})
foreach($compositionInput in $compositionInputs){$compositionPath=Join-Path $compositionRepo $compositionInput.path;if((Get-Item -LiteralPath $compositionPath).Length -ne $compositionInput.bytes -or (Get-FileHash -LiteralPath $compositionPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $compositionInput.sha256){throw 'Actual source input mismatch'}}
$compositionML=Join-Path $compositionRepo $compositionNames[6]
$compositionMutant=$null
if($Countercase -ne 'none'){
 $compositionText=Get-Content -LiteralPath $compositionML -Raw
 if($Countercase -eq 'bypass-admission'){
  $compositionNeedle='if(!resident||resident->profile!=RI_DEC2023_133D3705||resident->flow!=RI_TRANSFER||resident->boundary!=RI_MRET_BOUNDARY||equal(resident->return_target,word(0x9008))!=1)return stop(m,ML_BINDING,0x9008);'
  $compositionReplacement='/* MUTANT: missing MRET admission */'
  $compositionExpected='q->address.value==RAM+0xfffc&&q->data.value==0x6debe'
 }elseif($Countercase -eq 'cached-RAM0'){
  $compositionNeedle='if(!load(m,0x8198,m->r.s[2],&m->r.a[5],0))return m->flow;'
  $compositionReplacement='if(m->iterations==0&&!load(m,0x8198,m->r.s[2],&m->r.a[5],0))return m->flow;'
  $compositionExpected='q->target.value==(f.polls==1?0x200007d0u:(f.mutate_live?0x20000880u:0x20000800u))'
 }else{
  $compositionNeedle='return ml_loop_8180(m);'
  $compositionReplacement='(void)ml_loop_8180(m);m->flow=RI_RETURNED;m->budget+=8;return ml_main_suffix_9012(m);'
  $compositionExpected='q->pc==0x906e'
 }
 if(($compositionText.Split($compositionNeedle).Count-1) -ne 1){throw 'Unique mutation source'}
 $compositionML=Join-Path $compositionBuild ($Countercase+'.c')
 $compositionText.Replace($compositionNeedle,$compositionReplacement) | Set-Content -LiteralPath $compositionML
 $compositionMutant=$compositionML
}
$compositionSources=@((Join-Path $compositionRepo $compositionNames[0]),(Join-Path $compositionRepo $compositionNames[2]),(Join-Path $compositionRepo $compositionNames[4]),$compositionML,(Join-Path $compositionRoot 'test-composition.c'))
$compositionFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/Fo'+$compositionBuild+'/'))
foreach($compositionInclude in @('tsl9-v4160-reset-contract','tsl9-resident-entry-reference','tsl9-v4160-runtime-loop')){$compositionFlags+=('/I'+(Join-Path $compositionRepo ('experiments/'+$compositionInclude+'/src')))}
$compositionFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$compositionExe=Join-Path $compositionBuild 'host-composition.exe'
& $compositionCompiler @compositionFlags @compositionSources ('/Fe'+$compositionExe) /link /INCREMENTAL:NO 2>&1 | Set-Content -LiteralPath (Join-Path $compositionBuild 'compiler.log')
if($LASTEXITCODE -ne 0){throw ('Compilation must succeed: '+$compositionBuild)}
$compositionArguments=@($compositionInputs | ForEach-Object {Join-Path $compositionRepo $_.path})
$compositionOutput= & $compositionExe @compositionArguments 2>&1
$compositionExit=$LASTEXITCODE
$compositionOutput | Set-Content -LiteralPath (Join-Path $compositionBuild 'test-result.log')
if($Countercase -eq 'none'){
 if($compositionExit -ne 0){throw ('Composition failed: '+$compositionBuild)}
 $compositionResult=$compositionOutput | ConvertFrom-Json
 if(!$compositionResult.passed){throw 'Missing pass'}
}else{
 if($compositionExit -ne 1 -or !($compositionOutput -join "`n").Contains($compositionExpected)){throw ('Countercase missed actual gate: '+$compositionBuild)}
 $compositionResult=@{rejected=$true;actual_exit_code=$compositionExit;mutation=$Countercase;rejection=($compositionOutput -join "`n");mutant_sha256=(Get-FileHash -LiteralPath $compositionMutant -Algorithm SHA256).Hash.ToLowerInvariant()}
}
foreach($compositionName in $compositionNames){if($compositionPins[$compositionName] -ne (Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()){throw ('Source changed: '+$compositionName)}}
$compositionReceipt=@{schema='ID2966-RC-RI-ML-independent-host-composition-v1';passed=$true;mode=$compositionMode;countercase=$Countercase;source_sha256=$compositionPins;inputs=$compositionInputs;compiler=$compositionCompiler;compiler_sha256=(Get-FileHash -LiteralPath $compositionCompiler -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $compositionExe -Algorithm SHA256).Hash.ToLowerInvariant();result=$compositionResult;target_execution=$false;physical=$false;native_UND_closed=$false;nested_dispatch_synthetic_policy=$true}
$compositionReceipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $compositionBuild 'verification.json')
Write-Output ($compositionResult | ConvertTo-Json -Depth 12 -Compress)
Write-Output ('RECEIPT '+(Join-Path $compositionBuild 'verification.json'))
