param([switch]$Cpp)
$ErrorActionPreference='Stop'
$r26Src=Join-Path (Split-Path -Parent $PSScriptRoot) 'model-root/experiments/tsl9-contract-model/src'
$r26Vs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $r26Vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $r26Vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$r26Version=(Get-Content -LiteralPath (Join-Path $r26Vs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$r26Cl=Join-Path $r26Vs ('VC\Tools\MSVC\'+$r26Version+'\bin\Hostx64\x64\cl.exe')
$r26Mode=if($Cpp){'cpp'}else{'c'}
$r26Build=Join-Path $PSScriptRoot ('build-'+$r26Mode)
New-Item -ItemType Directory -Path $r26Build -Force|Out-Null
$r26Exe=Join-Path $r26Build ('feedback-'+[Guid]::NewGuid().ToString('N')+'.exe')
$r26Sources=@((Join-Path $r26Src 'dnd_actions.c'),(Join-Path $PSScriptRoot 'test_feedback.c'))
$r26Guard=@{};foreach($p in $r26Sources+@((Join-Path $r26Src 'dnd_actions.h'),$PSCommandPath)){$r26Guard[$p]=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$r26Flags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+$r26Src),('/Fo'+$r26Build+'\'))
$r26Flags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
& $r26Cl @r26Flags @r26Sources ('/Fe'+$r26Exe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent feedback compilation failed'}
$r26Lines=@(& $r26Exe);$r26Exit=$LASTEXITCODE
foreach($p in $r26Guard.Keys){if((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r26Guard[$p]){throw 'Input changed during test'}}
[pscustomobject]@{schema='R26-independent-feedback-execution';mode=$r26Mode;exit_code=$r26Exit;summary=@($r26Lines|Where-Object {$_ -like 'INDEPENDENT_FEEDBACK_RESULT*'});failure_examples=@($r26Lines|Where-Object {$_ -like 'FAIL*'}|Select-Object -First 10);exe=$r26Exe;exe_sha256=(Get-FileHash -LiteralPath $r26Exe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$r26Cl;compiler_sha256=(Get-FileHash -LiteralPath $r26Cl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$r26Flags;source_sha256=$r26Guard;source_guards_unchanged=$true;network=$false;original_executed=$false;emulated=$false;hardware=$false}|ConvertTo-Json -Depth 6 -Compress
exit $r26Exit

