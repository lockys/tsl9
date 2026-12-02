param([switch]$Cpp)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$model=[IO.Path]::GetFullPath((Join-Path $root '../../model-root/experiments/tsl9-contract-model'))
$vs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$version=(Get-Content -LiteralPath (Join-Path $vs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$cl=Join-Path $vs ('VC\Tools\MSVC\'+$version+'\bin\Hostx64\x64\cl.exe')
$lang=if($Cpp){'cpp'}else{'c'}
$build=Join-Path $root ('build-'+$lang)
[IO.Directory]::CreateDirectory($build)|Out-Null
$exe=Join-Path $build ('independent-runtime-binder-'+[Guid]::NewGuid().ToString('N')+'.exe')
$names=@('dnd_actions','report_packet','dnd_report','ble_transport','runtime_ble')
$inputs=@();foreach($name in $names){foreach($ext in @('c','h')){$inputs+=Join-Path $model ('src/'+$name+'.'+$ext)}}
$inputs+=Join-Path $root 'test_runtime_binder.c'
$inputs+=Join-Path $root '../test_independent_consumer.c'
$inputs+=$PSCommandPath
$before=@{};foreach($p in $inputs){$before[$p]=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$flags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $model 'src')),('/Fo'+$build+'\'))
$flags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$sources=@();foreach($name in $names){$sources+=Join-Path $model ('src/'+$name+'.c')}
$sources+=Join-Path $root 'test_runtime_binder.c'
& $cl @flags @sources ('/Fe'+$exe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent runtime binder compile failed'}
$lines=@(& $exe);$result=$LASTEXITCODE
foreach($p in $inputs){if((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $before[$p]){throw 'Independent input drift'}}
[pscustomobject]@{suite=('independent-runtime-binder-'+$lang);exit_code=$result;summary=@($lines|Where-Object{$_ -like 'INDEPENDENT_RUNTIME_BINDER_RESULT*'});failure_examples=@($lines|Where-Object{$_ -like 'FAIL*'}|Select-Object -First 12);compiler=$cl;compiler_sha256=(Get-FileHash -LiteralPath $cl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$flags;exe=$exe;exe_sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant();source_sha256=$before;network=$false;original_executed=$false;hardware=$false;over_air=$false}|ConvertTo-Json -Depth 5 -Compress
exit $result
