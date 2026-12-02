param([switch]$Cpp)
$ErrorActionPreference='Stop'
$reviewRoot=$PSScriptRoot
$modelRoot=[IO.Path]::GetFullPath((Join-Path $reviewRoot '../model-root/experiments/tsl9-contract-model'))
$vs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$version=(Get-Content -LiteralPath (Join-Path $vs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$cl=Join-Path $vs ('VC\Tools\MSVC\'+$version+'\bin\Hostx64\x64\cl.exe')
$mode=if($Cpp){'cpp'}else{'c'}
$build=Join-Path $reviewRoot ('build-'+$mode)
[IO.Directory]::CreateDirectory($build)|Out-Null
$exe=Join-Path $build ('independent-binder-'+[Guid]::NewGuid().ToString('N')+'.exe')
$inputs=@()
foreach($name in @('dnd_actions','report_packet','dnd_report')){foreach($ext in @('c','h')){$inputs+=Join-Path $modelRoot ('src/'+$name+'.'+$ext)}}
$inputs+=Join-Path $reviewRoot 'test_independent_binder.c'
$inputs+=$PSCommandPath
$before=@{};foreach($path in $inputs){$before[$path]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
$flags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $modelRoot 'src')),('/Fo'+$build+'\'))
$flags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$compile=@()
foreach($name in @('dnd_actions','report_packet','dnd_report')){$compile+=Join-Path $modelRoot ('src/'+$name+'.c')}
$compile+=Join-Path $reviewRoot 'test_independent_binder.c'
& $cl @flags @compile ('/Fe'+$exe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent binder compile failed'}
$lines=@(& $exe);$result=$LASTEXITCODE
foreach($path in $inputs){if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $before[$path]){throw 'Independent input drift'}}
[pscustomobject]@{suite=('independent-binder-'+$mode);exit_code=$result;summary=@($lines|Where-Object{$_ -like 'INDEPENDENT_BINDER_RESULT*'});failure_examples=@($lines|Where-Object{$_ -like 'FAIL*'}|Select-Object -First 8);compiler=$cl;compiler_sha256=(Get-FileHash -LiteralPath $cl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$flags;exe=$exe;exe_sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant();source_sha256=$before;network=$false;original_executed=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $result
