param([switch]$Cpp)
$ErrorActionPreference='Stop'
$ownRoot=$PSScriptRoot
$ownRepo=(Resolve-Path (Join-Path $ownRoot '../../..')).Path
$ownModel=Join-Path $ownRepo 'experiments/tsl9-resident-entry-reference'
$ownReset=Join-Path $ownRepo 'experiments/tsl9-v4160-reset-contract/src'
$ownCarrier=Join-Path $ownRepo 'apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023'
$ownMain=Join-Path $ownCarrier 'REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
$ownTail=Join-Path $ownCarrier 'REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin'
if((Get-FileHash -LiteralPath $ownMain -Algorithm SHA256).Hash.ToLowerInvariant() -ne '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'){throw 'Original main carrier hash'}
if((Get-FileHash -LiteralPath $ownTail -Algorithm SHA256).Hash.ToLowerInvariant() -ne '7416a8d7c1d595a759e14b05918b732a9168c6003af658359d8c3f452840b450'){throw 'Original tail136B hash'}
$ownVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $ownVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $ownVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$ownVersion=(Get-Content -LiteralPath (Join-Path $ownVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$ownCompiler=Join-Path $ownVs ('VC/Tools/MSVC/'+$ownVersion+'/bin/Hostx64/x64/cl.exe')
$ownMode=if($Cpp){'cpp'}else{'c'}
$ownBuild=Join-Path $ownRoot ('build/'+[guid]::NewGuid().ToString('N')+'-'+$ownMode)
New-Item -ItemType Directory -Path $ownBuild | Out-Null
$ownExe=Join-Path $ownBuild 'own.exe'
$ownFlags=@('/nologo','/W4','/WX','/Od',('/I'+(Join-Path $ownModel 'src')),('/I'+$ownReset),('/Fo'+$ownBuild+'/'))
$ownFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$ownFiles=@((Join-Path $ownModel 'src/resident_entry.c'),(Join-Path $ownModel 'src/resident_entry.h'),(Join-Path $ownModel 'src/reset_entry_bridge.c'),(Join-Path $ownModel 'src/reset_entry_bridge.h'),(Join-Path $ownReset 'reset_contract.h'),$ownMain,$ownTail,(Join-Path $ownRoot 'independent.c'),$PSCommandPath)
$ownPins=@{};foreach($ownFile in $ownFiles){$ownPins[$ownFile]=(Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()}
$ownLog=& $ownCompiler @ownFlags (Join-Path $ownModel 'src/resident_entry.c') (Join-Path $ownModel 'src/reset_entry_bridge.c') (Join-Path $ownRoot 'independent.c') ('/Fe'+$ownExe) /link /INCREMENTAL:NO 2>&1
$ownLog | Set-Content -LiteralPath (Join-Path $ownBuild 'compiler.log') -Encoding utf8
if($LASTEXITCODE -ne 0){throw ($ownLog -join [Environment]::NewLine)}
$ownOutput=& $ownExe $ownMain $ownTail
if($LASTEXITCODE -ne 0){throw 'Independent synthetic behavior failed'}
$ownTests=$ownOutput | ConvertFrom-Json
if(-not $ownTests.passed -or $ownTests.groups -ne 8){throw 'Eight independent groups required'}
foreach($ownFile in $ownPins.Keys){if($ownPins[$ownFile] -ne (Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Source drift'}}
$ownReceipt=@{passed=$true;mode=$ownMode;tests=$ownTests;source_sha256=$ownPins;executable=$ownExe;executable_sha256=(Get-FileHash -LiteralPath $ownExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$ownCompiler;compiler_sha256=(Get-FileHash -LiteralPath $ownCompiler -Algorithm SHA256).Hash.ToLowerInvariant();original_executed=$false;network=$false;hardware=$false;target_execution=$false;reference_candidate_only=$true}
$ownReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $ownBuild 'verification.json') -Encoding utf8
Write-Output ('OWN_RESULT '+(@{passed=$true;mode=$ownMode;tests=$ownTests;receipt=(Join-Path $ownBuild 'verification.json')}|ConvertTo-Json -Compress))
