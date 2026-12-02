param([switch]$Cpp,[string]$SourceRoot='')
$ErrorActionPreference='Stop'
$packetRoot=$PSScriptRoot
$packetModel=if($SourceRoot){(Resolve-Path -LiteralPath $SourceRoot).Path}else{Join-Path (Split-Path -Parent $packetRoot) 'model-root/experiments/tsl9-contract-model'}
$packetVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $packetVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $packetVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$packetVersion=(Get-Content -LiteralPath (Join-Path $packetVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$packetCl=Join-Path $packetVs ('VC\Tools\MSVC\'+$packetVersion+'\bin\Hostx64\x64\cl.exe')
$packetMode=if($Cpp){'cpp'}else{'c'}
$packetBuild=Join-Path $packetRoot ('build-'+$packetMode)
New-Item -ItemType Directory -Path $packetBuild -Force | Out-Null
$packetFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $packetModel 'src')),('/Fo'+$packetBuild+'\'))
$packetFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$packetExe=Join-Path $packetBuild ('test-gatt-'+[Guid]::NewGuid().ToString('N')+'.exe')
$packetSources=@((Join-Path $packetModel 'src/dnd_actions.c'),(Join-Path $packetModel 'src/gatt_parser.c'),(Join-Path $packetRoot 'test_gatt.c'))
$packetBefore=@{}
foreach($packetPath in $packetSources+@((Join-Path $packetModel 'src/gatt_parser.h'),(Join-Path $packetModel 'src/ble_transport.h'),(Join-Path $packetModel 'src/dnd_actions.h'),$PSCommandPath)){$packetBefore[$packetPath]=(Get-FileHash -LiteralPath $packetPath -Algorithm SHA256).Hash.ToLowerInvariant()}
& $packetCl @packetFlags @packetSources ('/Fe'+$packetExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent GATT compilation failed'}
$packetLines=@(& $packetExe);$packetExit=$LASTEXITCODE
foreach($packetPath in $packetBefore.Keys){if((Get-FileHash -LiteralPath $packetPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $packetBefore[$packetPath]){throw 'Independent GATT source changed during test'}}
$packetStdout=[Text.Encoding]::UTF8.GetBytes(($packetLines -join "`n")+"`n")
$packetHash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($packetStdout)).Replace('-','').ToLowerInvariant()
[pscustomobject]@{suite=('independent-gatt-'+$packetMode);exit_code=$packetExit;summary=@($packetLines | Where-Object {$_ -like 'INDEPENDENT_GATT_RESULT*'});failure_examples=@($packetLines | Where-Object {$_ -like 'FAIL*'} | Select-Object -First 12);stdout_sha256=$packetHash;exe=$packetExe;exe_sha256=(Get-FileHash -LiteralPath $packetExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$packetCl;compiler_sha256=(Get-FileHash -LiteralPath $packetCl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$packetFlags;source_sha256=$packetBefore;original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $packetExit
