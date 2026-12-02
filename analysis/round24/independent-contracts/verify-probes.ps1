param([switch]$Cpp)
$ErrorActionPreference='Stop'
$probeRoot=$PSScriptRoot
$probeModel=(Resolve-Path -LiteralPath (Join-Path $probeRoot '../model-root/experiments/tsl9-contract-model')).Path
$probeVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $probeVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $probeVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$probeVersion=(Get-Content -LiteralPath (Join-Path $probeVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$probeCl=Join-Path $probeVs ('VC/Tools/MSVC/'+$probeVersion+'/bin/Hostx64/x64/cl.exe')
$probeMode=if($Cpp){'cpp'}else{'c'}
$probeBuild=Join-Path $probeRoot ('build-'+$probeMode)
New-Item -ItemType Directory -Force -Path $probeBuild | Out-Null
$probeFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $probeModel 'src')),('/Fo'+$probeBuild+'\'))
$probeFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$probeNames=@('model','feature','boot_ram','general_ble','general_helpers','boot_startup','rom_candidate','rom_kernel','ram_bridge','native_callbacks','general_deep','general_reports','flash_page','spi_can','can_receive','dnd_actions')
$probeSources=@($probeNames | ForEach-Object {Join-Path $probeModel ('src/'+$_+'.c')})+@(Join-Path $probeRoot 'independent-probes.c')
$probeWatched=$probeSources+@(Get-ChildItem -LiteralPath (Join-Path $probeModel 'src') -Filter '*.h' | ForEach-Object FullName)+@(Join-Path $probeModel 'tests/test_dnd_actions.c')+@($PSCommandPath)
$probeBefore=@{};foreach($probePath in $probeWatched){$probeBefore[$probePath]=(Get-FileHash -LiteralPath $probePath -Algorithm SHA256).Hash.ToLowerInvariant()}
$probeExe=Join-Path $probeBuild ('independent-'+[Guid]::NewGuid().ToString('N')+'.exe')
& $probeCl @probeFlags @probeSources ('/Fe'+$probeExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'independent probe compile failed'}
$probeLines=@(& $probeExe);$probeExit=$LASTEXITCODE
foreach($probePath in $probeBefore.Keys){if((Get-FileHash -LiteralPath $probePath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $probeBefore[$probePath]){throw 'review input changed'}}
$probeBytes=[Text.Encoding]::UTF8.GetBytes(($probeLines -join "`n")+"`n")
$probeHash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($probeBytes)).Replace('-','').ToLowerInvariant()
[ordered]@{mode=$probeMode;exit_code=$probeExit;summaries=@($probeLines | Where-Object {$_ -like '*_RESULT*'});failures=@($probeLines | Where-Object {$_ -like 'FAIL*'});diagnostics=@($probeLines | Where-Object {$_ -like 'INNER_BOUNDARY*'});stdout_sha256=$probeHash;exe=$probeExe;exe_sha256=(Get-FileHash -LiteralPath $probeExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$probeCl;compiler_sha256=(Get-FileHash -LiteralPath $probeCl -Algorithm SHA256).Hash.ToLowerInvariant();source_sha256=$probeBefore;original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $probeExit
