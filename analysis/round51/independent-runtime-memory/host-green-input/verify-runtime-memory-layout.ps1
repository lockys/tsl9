param([switch]$Cpp)
$ErrorActionPreference='Stop'
$memoryRoot=$PSScriptRoot
$memoryVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $memoryVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $memoryVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$memoryVersion=(Get-Content -LiteralPath (Join-Path $memoryVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$memoryCompiler=Join-Path $memoryVs ('VC\Tools\MSVC\'+$memoryVersion+'\bin\Hostx64\x64\cl.exe')
$memoryMode=if($Cpp){'runtime-memory-layout-cpp'}else{'runtime-memory-layout-c'}
$memoryBuild=Join-Path $memoryRoot ('build/'+$memoryMode)
[IO.Directory]::CreateDirectory($memoryBuild)|Out-Null
$memoryExe=Join-Path $memoryBuild ('memory-layout-'+[Guid]::NewGuid().ToString('N')+'.exe')
$memoryRuntime=Join-Path $memoryRoot '../../apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
$memoryBoot=Join-Path $memoryRoot '../../apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin'
$memoryFiles=@('src/runtime_memory_layout.c','src/runtime_memory_layout.h','tests/test_runtime_memory_layout.c'|ForEach-Object {Join-Path $memoryRoot $_})+@($PSCommandPath,$memoryRuntime,$memoryBoot)
$memoryBefore=@{};foreach($memoryPath in $memoryFiles){$memoryBefore[$memoryPath]=(Get-FileHash -LiteralPath $memoryPath -Algorithm SHA256).Hash.ToLowerInvariant()}
if($memoryBefore[$memoryRuntime] -ne '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' -or $memoryBefore[$memoryBoot] -ne '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'){throw 'Fixed image identity mismatch'}
$memoryFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $memoryRoot 'src')),('/Fo'+$memoryBuild+'\'))
$memoryFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$memoryCompile=@(& $memoryCompiler @memoryFlags (Join-Path $memoryRoot 'src/runtime_memory_layout.c') (Join-Path $memoryRoot 'tests/test_runtime_memory_layout.c') ('/Fe'+$memoryExe) /link /INCREMENTAL:NO)
if($LASTEXITCODE -ne 0){throw ('Offline memory checker compile failed: '+($memoryCompile -join ' '))}
$memoryLines=@(& $memoryExe $memoryRuntime $memoryBoot);$memoryExit=$LASTEXITCODE
$memorySummaries=@($memoryLines|Where-Object {$_ -like 'RUNTIME_MEMORY_RESULT *'})
if($memorySummaries.Count -ne 1){throw 'Missing complete checker result'}
$memoryResult=$memorySummaries[0].Substring('RUNTIME_MEMORY_RESULT '.Length)|ConvertFrom-Json
foreach($memoryPath in $memoryBefore.Keys){if((Get-FileHash -LiteralPath $memoryPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $memoryBefore[$memoryPath]){throw 'Input changed'}}
[pscustomobject]@{suite=$memoryMode;passed=($memoryExit -eq 0 -and $memoryResult.passed);exit_code=$memoryExit;result=$memoryResult;failure_examples=@($memoryLines|Where-Object {$_ -like 'FAIL*'}|Select-Object -First 12);exe=$memoryExe;exe_sha256=(Get-FileHash -LiteralPath $memoryExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$memoryCompiler;compiler_sha256=(Get-FileHash -LiteralPath $memoryCompiler -Algorithm SHA256).Hash.ToLowerInvariant();flags=$memoryFlags;source_sha256=$memoryBefore;network=$false;original_executed=$false;reconstructed_target_executed=$false;emulation=$false;hardware=$false;native_bin=$false}|ConvertTo-Json -Depth 8 -Compress
exit $memoryExit
