param([Parameter(Mandatory=$true)][string]$ModelRoot,[switch]$Cpp,[string]$Label='current')
$ErrorActionPreference='Stop'
$indRoot=$PSScriptRoot
$indModel=(Resolve-Path -LiteralPath $ModelRoot).Path
$indVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $indVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $indVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$indVersion=(Get-Content -LiteralPath (Join-Path $indVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$indCl=Join-Path $indVs ('VC\Tools\MSVC\'+$indVersion+'\bin\Hostx64\x64\cl.exe')
$indLanguage=if($Cpp){'cpp'}else{'c'}
if($Label -notmatch '^[a-z0-9-]+$'){throw 'Invalid label'}
$indBuild=Join-Path $indRoot ('build-'+$Label+'-'+$indLanguage)
New-Item -ItemType Directory -Path $indBuild -Force | Out-Null
$indFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $indModel 'src')),('/Fo'+$indBuild+'\'))
$indFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$indExe=Join-Path $indBuild ('independent-report-'+[Guid]::NewGuid().ToString('N')+'.exe')
$indSources=@((Join-Path $indModel 'src/dnd_actions.c'),(Join-Path $indRoot 'test_report_contract.c'))
$indBefore=@{}
foreach($indPath in $indSources+@((Join-Path $indModel 'src/dnd_actions.h'),$PSCommandPath)){$indBefore[$indPath]=(Get-FileHash -LiteralPath $indPath -Algorithm SHA256).Hash.ToLowerInvariant()}
& $indCl @indFlags @indSources ('/Fe'+$indExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent report compilation failed'}
$indLines=@(& $indExe);$indExit=$LASTEXITCODE
foreach($indPath in $indBefore.Keys){if((Get-FileHash -LiteralPath $indPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $indBefore[$indPath]){throw 'Input changed during independent report test'}}
$indBytes=[Text.Encoding]::UTF8.GetBytes(($indLines -join "`n")+"`n")
$indHash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($indBytes)).Replace('-','').ToLowerInvariant()
[pscustomobject]@{suite='independent-report';language=$indLanguage;label=$Label;exit_code=$indExit;summary=@($indLines|Where-Object {$_ -like 'INDEPENDENT_REPORT_RESULT*'});failure_examples=@($indLines|Where-Object {$_ -like 'FAIL*'}|Select-Object -First 8);stdout_sha256=$indHash;exe=$indExe;exe_sha256=(Get-FileHash -LiteralPath $indExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$indCl;compiler_sha256=(Get-FileHash -LiteralPath $indCl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$indFlags;source_sha256=$indBefore;inputs_unchanged=$true;original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $indExit
