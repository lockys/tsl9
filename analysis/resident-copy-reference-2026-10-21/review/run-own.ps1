param([switch]$Cpp)
$ErrorActionPreference='Stop'
$ownRoot=$PSScriptRoot
$ownRepo=(Resolve-Path (Join-Path $ownRoot '../../..')).Path
$ownModel=Join-Path $ownRepo 'experiments/tsl9-resident-copy-reference'
$ownUid=Join-Path $ownRepo 'experiments/tsl9-boot2580-uid-helper'
$ownCommand=Join-Path $ownRepo 'experiments/tsl9-boot2580-command-adapter'
$ownVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $ownVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $ownVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$ownVersion=(Get-Content -LiteralPath (Join-Path $ownVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$ownCompiler=Join-Path $ownVs ('VC/Tools/MSVC/'+$ownVersion+'/bin/Hostx64/x64/cl.exe')
$ownMode=if($Cpp){'cpp'}else{'c'}
$ownBuild=Join-Path $ownRoot ('build/'+[guid]::NewGuid().ToString('N')+'-'+$ownMode)
New-Item -ItemType Directory -Path $ownBuild | Out-Null
$ownExe=Join-Path $ownBuild 'own.exe'
$ownFlags=@('/nologo','/W4','/WX','/Od',('/I'+(Join-Path $ownModel 'src')),('/I'+(Join-Path $ownUid 'src')),('/I'+(Join-Path $ownCommand 'src')),('/Fo'+$ownBuild+'/'))
$ownFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$ownFiles=@((Join-Path $ownModel 'src/reference_copy.c'),(Join-Path $ownModel 'src/reference_copy.h'),(Join-Path $ownUid 'src/uid_helper.c'),(Join-Path $ownUid 'src/uid_helper.h'),(Join-Path $ownCommand 'src/boot_command.h'),(Join-Path $ownRoot 'independent.c'),$PSCommandPath)
$ownPins=@{};foreach($ownFile in $ownFiles){$ownPins[$ownFile]=(Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()}
$ownLog=& $ownCompiler @ownFlags (Join-Path $ownModel 'src/reference_copy.c') (Join-Path $ownUid 'src/uid_helper.c') (Join-Path $ownRoot 'independent.c') ('/Fe'+$ownExe) /link /INCREMENTAL:NO 2>&1
$ownLog | Set-Content -LiteralPath (Join-Path $ownBuild 'compiler.log') -Encoding utf8
if($LASTEXITCODE -ne 0){throw ($ownLog -join [Environment]::NewLine)}
$ownOutput=& $ownExe
if($LASTEXITCODE -ne 0){throw 'Independent synthetic behavior failed'}
$ownTests=$ownOutput | ConvertFrom-Json
if(-not $ownTests.passed -or $ownTests.groups -ne 9){throw 'Nine independent groups required'}
foreach($ownFile in $ownPins.Keys){if($ownPins[$ownFile] -ne (Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Source drift'}}
$ownReceipt=@{passed=$true;mode=$ownMode;tests=$ownTests;source_sha256=$ownPins;executable=$ownExe;executable_sha256=(Get-FileHash -LiteralPath $ownExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$ownCompiler;compiler_sha256=(Get-FileHash -LiteralPath $ownCompiler -Algorithm SHA256).Hash.ToLowerInvariant();original_executed=$false;network=$false;hardware=$false;target_execution=$false;actual_UID_read=$false}
$ownReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $ownBuild 'verification.json') -Encoding utf8
Write-Output ('OWN_RESULT '+(@{passed=$true;mode=$ownMode;tests=$ownTests;receipt=(Join-Path $ownBuild 'verification.json')}|ConvertTo-Json -Compress))
