param([switch]$Cpp)
$ErrorActionPreference='Stop'
$counterRoot=$PSScriptRoot
$counterRepo=(Resolve-Path (Join-Path $counterRoot '../../..')).Path
$counterVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $counterVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $counterVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$counterVersion=(Get-Content -LiteralPath (Join-Path $counterVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$counterCompiler=Join-Path $counterVs ('VC/Tools/MSVC/'+$counterVersion+'/bin/Hostx64/x64/cl.exe')
$counterMode=if($Cpp){'cpp'}else{'c'}
$counterBuild=Join-Path $counterRoot ('build/counter-'+[Guid]::NewGuid().ToString('N')+'-'+$counterMode)
New-Item -ItemType Directory -Path $counterBuild | Out-Null
$counterOriginal=Join-Path $counterRepo 'experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c'
$counterOriginalHash=(Get-FileHash -LiteralPath $counterOriginal -Algorithm SHA256).Hash.ToLowerInvariant()
$counterText=Get-Content -LiteralPath $counterOriginal -Raw
$counterNeedle='memset(&source,0,sizeof source);source.kind=FP_ADDRESS;source.address=q->args[1].value;'
if(($counterText.Split($counterNeedle).Count-1) -ne 1){throw 'Snapshot mutation source mismatch'}
$counterReplacement='uint8_t snapshot[256], masks[256]; if(!engine->memory||q->args[1].value<TF_RAM_BASE||q->args[1].value-TF_RAM_BASE>TF_RAM_SIZE-256)return BC_HALT; memcpy(snapshot,engine->memory->ram+q->args[1].value-TF_RAM_BASE,256); memcpy(masks,engine->memory->known+q->args[1].value-TF_RAM_BASE,256); memset(&source,0,sizeof source);source.kind=FP_VALUE_VIEW;source.data=snapshot;source.known=masks;source.available=256;'
$counterMutant=Join-Path $counterBuild 'snapshot-bridge.c'
$counterText.Replace($counterNeedle,$counterReplacement) | Set-Content -LiteralPath $counterMutant
$counterSources=@((Join-Path $counterRepo 'experiments/tsl9-boot2580-command-adapter/src/boot_command.c'),$counterMutant,(Join-Path $counterRepo 'experiments/tsl9-contract-model/src/flash_page.c'),(Join-Path $counterRoot 'test-composition.c'))
$counterFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $counterRepo 'experiments/tsl9-boot2580-command-adapter/src')),('/I'+(Join-Path $counterRepo 'experiments/tsl9-contract-model/src')),('/Fo'+$counterBuild+'/'))
$counterFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$counterExe=Join-Path $counterBuild 'snapshot-negative.exe'
& $counterCompiler @counterFlags @counterSources ('/Fe'+$counterExe) /link /INCREMENTAL:NO 2>&1 | Set-Content -LiteralPath (Join-Path $counterBuild 'compiler.log')
if($LASTEXITCODE -ne 0){throw ('Countercase must compile: '+$counterBuild)}
$counterOutput= & $counterExe 2>&1
$counterExit=$LASTEXITCODE
$counterOutput | Set-Content -LiteralPath (Join-Path $counterBuild 'rejection.log')
if($counterExit -eq 0 -or ($counterOutput -join "`n") -notmatch 'q->value==v.value&&q->known==v.known'){throw 'Missing actual live-value rejection'}
if($counterOriginalHash -ne (Get-FileHash -LiteralPath $counterOriginal -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Original bridge changed'}
$counterReceipt=@{schema='BOOT2580-snapshot-bridge-actual-countercase-v1';passed=$true;mode=$counterMode;original_bridge_sha256=$counterOriginalHash;mutant_sha256=(Get-FileHash -LiteralPath $counterMutant -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $counterExe -Algorithm SHA256).Hash.ToLowerInvariant();actual_exit_code=$counterExit;rejection=($counterOutput -join "`n");mutation='FP_ADDRESS live SRAM replaced by 256B FP_VALUE_VIEW snapshot before CSR_CLEAR';target_execution=$false;hardware=$false}
$counterReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $counterBuild 'verification.json')
Write-Output ($counterReceipt | ConvertTo-Json -Depth 8 -Compress)
Write-Output ('RECEIPT '+(Join-Path $counterBuild 'verification.json'))
