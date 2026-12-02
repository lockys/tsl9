$ErrorActionPreference='Stop'
$mutRoot=$PSScriptRoot
$mutRepo=(Resolve-Path (Join-Path $mutRoot '../../..')).Path
$mutModel=Join-Path $mutRepo 'experiments/tsl9-v4160-system-clock-query'
$mutResident=Join-Path $mutRepo 'experiments/tsl9-resident-entry-reference/src'
$mutVs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module (Join-Path $mutVs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $mutVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$mutVersion=(Get-Content -LiteralPath (Join-Path $mutVs 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$mutCompiler=Join-Path $mutVs ('VC/Tools/MSVC/'+$mutVersion+'/bin/Hostx64/x64/cl.exe')
$mutPlan=Get-Content -LiteralPath (Join-Path $mutRoot 'mutants/plan.json') -Raw | ConvertFrom-Json
if((Get-FileHash -LiteralPath (Join-Path $mutModel 'src/system_clock_query.c') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $mutPlan.original_source_sha256){throw 'Frozen model source changed'}
$mutRows=@()
foreach($mutMode in @('c','cpp')){foreach($mutCase in $mutPlan.fixtures){
 $mutSource=Join-Path $mutRoot $mutCase.path
 if((Get-FileHash -LiteralPath $mutSource -Algorithm SHA256).Hash.ToLowerInvariant() -ne $mutCase.sha256){throw 'Mutant source hash'}
 $mutBuild=Join-Path $mutRoot ('mutants/build/'+$mutMode+'-'+$mutCase.case)
 if(Test-Path -LiteralPath $mutBuild){throw 'Create-only mutant build'}
 New-Item -ItemType Directory -Path $mutBuild | Out-Null
 $mutExe=Join-Path $mutBuild 'negative.exe'
 $mutFlags=@('/nologo','/W4','/WX','/Od',('/I'+(Join-Path $mutModel 'src')),('/I'+$mutResident),('/I'+(Join-Path $mutRepo 'experiments/tsl9-v4160-runtime-loop/src')),('/Fo'+$mutBuild+'/'))
 $mutFlags+=if($mutMode -eq 'cpp'){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
 $mutLog=& $mutCompiler @mutFlags $mutSource (Join-Path $mutRoot 'independent.c') ('/Fe'+$mutExe) /link /INCREMENTAL:NO 2>&1
 $mutLog | Set-Content -LiteralPath (Join-Path $mutBuild 'compiler.log') -Encoding utf8
 if($LASTEXITCODE -ne 0){throw 'Negative must compile successfully before behavior rejection'}
 $mutOutput=& $mutExe 2>&1
 $mutExit=$LASTEXITCODE
 $mutText=$mutOutput -join [Environment]::NewLine
 $mutText | Set-Content -LiteralPath (Join-Path $mutBuild 'test-output.txt') -Encoding utf8
 if($mutExit -ne 1 -or -not $mutText.Contains('own line') -or -not $mutText.Contains($mutCase.required_failure_text)){throw 'Negative did not fail the required independent behavioral assertion'}
 $mutRows+=@{mode=$mutMode;case=$mutCase.case;passed=$true;rejected=$true;exit_code=$mutExit;source=$mutCase.path;source_sha256=$mutCase.sha256;executable=$mutExe;executable_sha256=(Get-FileHash -LiteralPath $mutExe -Algorithm SHA256).Hash.ToLowerInvariant();failure=$mutText}
}}
@{passed=$true;records=$mutRows;compiler=$mutCompiler;compiler_sha256=(Get-FileHash -LiteralPath $mutCompiler -Algorithm SHA256).Hash.ToLowerInvariant();harness_sha256=(Get-FileHash -LiteralPath (Join-Path $mutRoot 'independent.c') -Algorithm SHA256).Hash.ToLowerInvariant();original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $mutRoot 'mutants/verification.json') -Encoding utf8
Write-Output ('MUTANT_RESULT '+(@{passed=$true;records=$mutRows.Count;original_executed=$false}|ConvertTo-Json -Compress))
