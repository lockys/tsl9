param([switch]$Cpp)
$ErrorActionPreference='Stop'
$caseRoot=$PSScriptRoot
$caseRepo=(Resolve-Path (Join-Path $caseRoot '../../..')).Path
$caseVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $caseVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $caseVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$caseVersion=(Get-Content -LiteralPath (Join-Path $caseVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$caseCompiler=Join-Path $caseVs ('VC/Tools/MSVC/'+$caseVersion+'/bin/Hostx64/x64/cl.exe')
$caseMode=if($Cpp){'cpp'}else{'c'}
$caseBuild=Join-Path $caseRoot ('build/'+[Guid]::NewGuid().ToString('N')+'-'+$caseMode)
New-Item -ItemType Directory -Path $caseBuild | Out-Null
$caseFiles=@('experiments/tsl9-boot2580-command-adapter/src/boot_command.c','experiments/tsl9-boot2580-command-adapter/src/boot_command.h','experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c','experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.h','experiments/tsl9-contract-model/src/flash_page.c','experiments/tsl9-contract-model/src/flash_page.h','experiments/tsl9-contract-model/src/feature.h','apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/test-composition.c','apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/verify.ps1')
$casePins=@{}
foreach($caseName in $caseFiles){$casePins[$caseName]=(Get-FileHash -LiteralPath (Join-Path $caseRepo $caseName) -Algorithm SHA256).Hash.ToLowerInvariant()}
$caseSources=@($caseFiles[0],$caseFiles[2],$caseFiles[4],$caseFiles[7]) | ForEach-Object {Join-Path $caseRepo $_}
$caseFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $caseRepo 'experiments/tsl9-boot2580-command-adapter/src')),('/I'+(Join-Path $caseRepo 'experiments/tsl9-contract-model/src')),('/Fo'+$caseBuild+'/'))
$caseFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$caseExe=Join-Path $caseBuild 'host-composition.exe'
& $caseCompiler @caseFlags @caseSources ('/Fe'+$caseExe) /link /INCREMENTAL:NO 2>&1 | Set-Content -LiteralPath (Join-Path $caseBuild 'compiler.log')
if($LASTEXITCODE -ne 0){throw ('Compilation failed: '+$caseBuild)}
$caseResult= & $caseExe
if($LASTEXITCODE -ne 0){throw ('Composition test failed: '+$caseBuild)}
$caseResult | Set-Content -LiteralPath (Join-Path $caseBuild 'test-result.json')
$caseParsed=$caseResult | ConvertFrom-Json
if(!$caseParsed.passed){throw 'Missing pass'}
foreach($caseName in $caseFiles){if($casePins[$caseName] -ne (Get-FileHash -LiteralPath (Join-Path $caseRepo $caseName) -Algorithm SHA256).Hash.ToLowerInvariant()){throw ('Source changed: '+$caseName)}}
$caseReceipt=@{schema='BOOT2580-BC-FP-host-composition-v1';passed=$true;mode=$caseMode;source_sha256=$casePins;compiler=$caseCompiler;compiler_sha256=(Get-FileHash -LiteralPath $caseCompiler -Algorithm SHA256).Hash.ToLowerInvariant();executable_sha256=(Get-FileHash -LiteralPath $caseExe -Algorithm SHA256).Hash.ToLowerInvariant();result=$caseParsed;target_execution=$false;native_ABI_proved=$false;Flash_persistence_proved=$false;UID_packet_created=$false}
$caseReceipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $caseBuild 'verification.json')
Write-Output ($caseReceipt | ConvertTo-Json -Depth 12 -Compress)
Write-Output ('RECEIPT '+(Join-Path $caseBuild 'verification.json'))
