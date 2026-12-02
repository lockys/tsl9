param([switch]$Cpp,[ValidateSet('none','skip-missing-read','early-mret')][string]$Countercase='none')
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
$compositionNames=@('experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-v4160-reset-contract/src/reset_contract.h','experiments/tsl9-resident-entry-reference/src/resident_entry.c','experiments/tsl9-resident-entry-reference/src/resident_entry.h','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.c','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.h','experiments/tsl9-resident-copy-reference/src/reference_copy.c','experiments/tsl9-resident-copy-reference/src/reference_copy.h','experiments/tsl9-boot2580-uid-helper/src/uid_helper.h','experiments/tsl9-boot2580-command-adapter/src/boot_command.h','apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition/test-composition.c','apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition/verify.ps1')
$compositionPins=@{}
foreach($compositionName in $compositionNames){$compositionPins[$compositionName]=(Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()}
$compositionInputs=@(
 @{path='exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';bytes=76800;sha256='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'},
 @{path='apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin';bytes=191078;sha256='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'},
 @{path='apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin';bytes=136;sha256='7416a8d7c1d595a759e14b05918b732a9168c6003af658359d8c3f452840b450'})
foreach($compositionInput in $compositionInputs){$compositionInputPath=Join-Path $compositionRepo $compositionInput.path;if((Get-Item -LiteralPath $compositionInputPath).Length -ne $compositionInput.bytes -or (Get-FileHash -LiteralPath $compositionInputPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $compositionInput.sha256){throw 'Actual input source mismatch'}}
$compositionRI=Join-Path $compositionRepo $compositionNames[2]
$compositionMutant=$null
if($Countercase -ne 'none'){
 $compositionText=Get-Content -LiteralPath $compositionRI -Raw
 if($Countercase -eq 'skip-missing-read'){
  $compositionNeedle='while(m->a1.value<=m->a2.value){'
  $compositionReplacement=$compositionNeedle+'if(m->stage==RI_COPY2&&m->a0.value==0x6eb2c){m->a1.value+=4;m->a0.value+=4;continue;}'
 }else{
  $compositionNeedle='if(!initialize(m))return m->flow;'
  $compositionReplacement='(void)initialize(m);'
 }
 if(($compositionText.Split($compositionNeedle).Count-1) -ne 1){throw 'Unique countercase mutation source'}
 $compositionRI=Join-Path $compositionBuild ($Countercase+'.c')
 $compositionText.Replace($compositionNeedle,$compositionReplacement) | Set-Content -LiteralPath $compositionRI
 $compositionMutant=$compositionRI
}
$compositionSources=@((Join-Path $compositionRepo $compositionNames[0]),$compositionRI,(Join-Path $compositionRepo $compositionNames[4]),(Join-Path $compositionRepo $compositionNames[6]),(Join-Path $compositionRoot 'test-composition.c'))
$compositionFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/Fo'+$compositionBuild+'/'))
foreach($compositionInclude in @('tsl9-v4160-reset-contract','tsl9-resident-entry-reference','tsl9-resident-copy-reference','tsl9-boot2580-uid-helper','tsl9-boot2580-command-adapter')){$compositionFlags+=('/I'+(Join-Path $compositionRepo ('experiments/'+$compositionInclude+'/src')))}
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
 $compositionExpected=if($Countercase -eq 'skip-missing-read'){'f.unknown_word_stores==1&&rget(q->address.value,4).known==0'}else{'f.entry.gp.value==GP&&f.entry.sp.value==RAM+0x10000&&f.entry.ra.value==0x6debe'}
 if($compositionExit -ne 1 -or !($compositionOutput -join "`n").Contains($compositionExpected)){throw ('Actual countercase missed missing-source/early-MRET gate: '+$compositionBuild)}
 $compositionResult=@{rejected=$true;actual_exit_code=$compositionExit;rejection=($compositionOutput -join "`n");mutation=$Countercase;mutant_sha256=(Get-FileHash -LiteralPath $compositionMutant -Algorithm SHA256).Hash.ToLowerInvariant()}
}
foreach($compositionName in $compositionNames){if($compositionPins[$compositionName] -ne (Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionName) -Algorithm SHA256).Hash.ToLowerInvariant()){throw ('Source changed: '+$compositionName)}}
foreach($compositionInput in $compositionInputs){if((Get-FileHash -LiteralPath (Join-Path $compositionRepo $compositionInput.path) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $compositionInput.sha256){throw 'Input changed'}}
$compositionReceipt=@{schema='ID2966-reset-V131-RI-RP-host-composition-v1';passed=$true;mode=$compositionMode;countercase=$Countercase;source_sha256=$compositionPins;inputs=$compositionInputs;compiler=$compositionCompiler;compiler_sha256=(Get-FileHash -LiteralPath $compositionCompiler -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $compositionExe -Algorithm SHA256).Hash.ToLowerInvariant();result=$compositionResult;target_execution=$false;physical=$false;native_UND_closed=$false}
$compositionReceipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $compositionBuild 'verification.json')
Write-Output ($compositionResult | ConvertTo-Json -Depth 12 -Compress)
Write-Output ('RECEIPT '+(Join-Path $compositionBuild 'verification.json'))
