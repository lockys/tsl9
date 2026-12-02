param([switch]$Cpp)
$ErrorActionPreference='Stop'
$auditRoot=$PSScriptRoot
$auditW=(Resolve-Path (Join-Path $auditRoot '..\..\..')).Path
$auditModel=Join-Path $auditW 'experiments\tsl9-v4160-irq-frame-contract'
$auditVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $auditVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $auditVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$auditVersion=(Get-Content -LiteralPath (Join-Path $auditVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$auditCompiler=Join-Path $auditVs ('VC\Tools\MSVC\'+$auditVersion+'\bin\Hostx64\x64\cl.exe')
$auditMode=if($Cpp){'cpp'}else{'c'}
$auditBuild=Join-Path $auditRoot ('build\'+[Guid]::NewGuid().ToString('N')+'-'+$auditMode)
New-Item -ItemType Directory -Path $auditBuild|Out-Null
$auditSources=@((Join-Path $auditModel 'src\irq_frames.c'),(Join-Path $auditModel 'src\irq_frames.h'),(Join-Path $auditRoot 'independent_cases.c'),$PSCommandPath)
$auditPins=@{}
foreach($auditPath in $auditSources){$auditPins[$auditPath]=(Get-FileHash -LiteralPath $auditPath -Algorithm SHA256).Hash.ToLowerInvariant()}
$auditExe=Join-Path $auditBuild 'independent-irq-frame-cases.exe'
$auditFlags=@('/nologo','/W4','/WX','/Od',('/I'+(Join-Path $auditModel 'src')),('/Fo'+$auditBuild+'\'))
$auditFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
& $auditCompiler @auditFlags (Join-Path $auditModel 'src\irq_frames.c') (Join-Path $auditRoot 'independent_cases.c') ('/Fe'+$auditExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent synthetic harness compilation failed'}
$auditOutput=& $auditExe 2>&1
$auditExit=$LASTEXITCODE
$auditOutput|Set-Content -LiteralPath (Join-Path $auditBuild 'host-test.log') -Encoding utf8
if($auditExit -ne 0){throw ('Independent synthetic harness failed: '+$auditOutput)}
foreach($auditPath in $auditSources){if($auditPins[$auditPath] -ne (Get-FileHash -LiteralPath $auditPath -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Source changed during independent run'}}
$auditResult=@{passed=$true;mode=$auditMode;exit_code=$auditExit;output="$auditOutput";source_sha256=$auditPins;executable=(Get-Item -LiteralPath $auditExe).FullName;executable_sha256=(Get-FileHash -LiteralPath $auditExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler_sha256=(Get-FileHash -LiteralPath $auditCompiler -Algorithm SHA256).Hash.ToLowerInvariant();synthetic_only=$true;target_executed=$false;emulation=$false;network=$false;hardware=$false}
$auditReceipt=Join-Path $auditBuild 'verification.json'
$auditResult|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $auditReceipt -Encoding utf8
Write-Output ('FRAME_REVIEW_RESULT '+(@{passed=$true;receipt=$auditReceipt;mode=$auditMode}|ConvertTo-Json -Compress))
