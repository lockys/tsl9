param([switch]$Cpp)
$ErrorActionPreference='Stop'
$ownRoot=$PSScriptRoot
$ownRepo=(Resolve-Path (Join-Path $ownRoot '../../..')).Path
$ownModel=Join-Path $ownRepo 'experiments/tsl9-apk-tx-contract'
$ownVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $ownVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $ownVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$ownVersion=(Get-Content -LiteralPath (Join-Path $ownVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$ownCompiler=Join-Path $ownVs ('VC/Tools/MSVC/'+$ownVersion+'/bin/Hostx64/x64/cl.exe')
$ownMode=if($Cpp){'cpp'}else{'c'}
$ownBuild=Join-Path $ownRoot ('build/'+[guid]::NewGuid().ToString('N')+'-'+$ownMode)
New-Item -ItemType Directory -Path $ownBuild | Out-Null
$ownExe=Join-Path $ownBuild 'own.exe'
$ownFlags=@('/nologo','/W4','/WX','/Od',('/I'+(Join-Path $ownModel 'src')),('/Fo'+$ownBuild+'/'))
$ownFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$ownPins=@{}
foreach($ownFile in @((Join-Path $ownModel 'src/apk_tx.c'),(Join-Path $ownModel 'src/apk_tx.h'),(Join-Path $ownRoot 'independent.c'),$PSCommandPath)){$ownPins[$ownFile]=(Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()}
$ownLog=& $ownCompiler @ownFlags (Join-Path $ownModel 'src/apk_tx.c') (Join-Path $ownRoot 'independent.c') ('/Fe'+$ownExe) /link /INCREMENTAL:NO 2>&1
$ownLog | Set-Content -LiteralPath (Join-Path $ownBuild 'compiler.log') -Encoding utf8
if($LASTEXITCODE -ne 0){throw ($ownLog -join [Environment]::NewLine)}
$ownOutput=& $ownExe
if($LASTEXITCODE -ne 0){throw 'Independent synthetic behavior failed'}
$ownTests=$ownOutput | ConvertFrom-Json
if(-not $ownTests.passed -or $ownTests.groups -ne 8){throw 'Eight independent groups required'}
foreach($ownFile in $ownPins.Keys){if($ownPins[$ownFile] -ne (Get-FileHash -LiteralPath $ownFile -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Source drift'}}
$ownReceipt=@{passed=$true;mode=$ownMode;tests=$ownTests;source_sha256=$ownPins;executable=$ownExe;executable_sha256=(Get-FileHash -LiteralPath $ownExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$ownCompiler;compiler_sha256=(Get-FileHash -LiteralPath $ownCompiler -Algorithm SHA256).Hash.ToLowerInvariant();original_executed=$false;network=$false;BLE=$false;hardware=$false}
$ownReceipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $ownBuild 'verification.json') -Encoding utf8
Write-Output ('OWN_RESULT '+(@{passed=$true;mode=$ownMode;tests=$ownTests;receipt=(Join-Path $ownBuild 'verification.json')}|ConvertTo-Json -Compress))
