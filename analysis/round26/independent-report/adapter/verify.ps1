param([Parameter(Mandatory=$true)][string]$ModelRoot,[switch]$Cpp)
$ErrorActionPreference='Stop'
$adaRoot=$PSScriptRoot
$adaModel=(Resolve-Path -LiteralPath $ModelRoot).Path
$adaRepo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..\..')).Path
$adaInput=Join-Path $adaRepo 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
if((Get-FileHash -LiteralPath $adaInput -Algorithm SHA256).Hash.ToLowerInvariant() -ne '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'){throw 'Runtime identity mismatch'}
$adaVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $adaVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $adaVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$adaVersion=(Get-Content -LiteralPath (Join-Path $adaVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$adaCl=Join-Path $adaVs ('VC\Tools\MSVC\'+$adaVersion+'\bin\Hostx64\x64\cl.exe')
$adaLanguage=if($Cpp){'cpp'}else{'c'}
$adaBuild=Join-Path $adaRoot ('build-'+$adaLanguage)
New-Item -ItemType Directory -Path $adaBuild -Force | Out-Null
$adaFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $adaModel 'src')),('/Fo'+$adaBuild+'\'))
$adaFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$adaExe=Join-Path $adaBuild ('adapter-'+[Guid]::NewGuid().ToString('N')+'.exe')
$adaNames=@('model.c','feature.c','boot_ram.c','general_ble.c','general_helpers.c','dnd_actions.c','boot_startup.c','rom_candidate.c','rom_kernel.c','ram_bridge.c','native_callbacks.c','general_deep.c','general_reports.c','flash_page.c','spi_can.c','can_receive.c')
$adaSources=@($adaNames|ForEach-Object {Join-Path $adaModel ('src/'+$_)})+@((Join-Path $adaRoot 'adapter_test.c'))
$adaBefore=@{}
foreach($adaPath in $adaSources+@(Get-ChildItem -LiteralPath (Join-Path $adaModel 'src') -Filter '*.h' | ForEach-Object FullName)+@($PSCommandPath,$adaInput)){$adaBefore[$adaPath]=(Get-FileHash -LiteralPath $adaPath -Algorithm SHA256).Hash.ToLowerInvariant()}
& $adaCl @adaFlags @adaSources ('/Fe'+$adaExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent adapter compilation failed'}
$adaLines=@(& $adaExe $adaInput);$adaExit=$LASTEXITCODE
foreach($adaPath in $adaBefore.Keys){if((Get-FileHash -LiteralPath $adaPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $adaBefore[$adaPath]){throw 'Input changed during independent adapter verification'}}
$adaBytes=[Text.Encoding]::UTF8.GetBytes(($adaLines -join "`n")+"`n")
$adaHash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($adaBytes)).Replace('-','').ToLowerInvariant()
[pscustomobject]@{suite='independent-adapter';language=$adaLanguage;exit_code=$adaExit;summary=@($adaLines|Where-Object {$_ -like 'INDEPENDENT_ADAPTER_RESULT*'});failure_examples=@($adaLines|Where-Object {$_ -like 'FAIL*'}|Select-Object -First 8);stdout_sha256=$adaHash;exe=$adaExe;exe_sha256=(Get-FileHash -LiteralPath $adaExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$adaCl;compiler_sha256=(Get-FileHash -LiteralPath $adaCl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$adaFlags;source_sha256=$adaBefore;inputs_unchanged=$true;original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $adaExit
