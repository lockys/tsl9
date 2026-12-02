param([switch]$Cpp,[switch]$Red)
$ErrorActionPreference='Stop'
$r51Own=[IO.Path]::GetFullPath($PSScriptRoot)
$r51Input=Join-Path $r51Own $(if($Red){'host-red-input'}else{'host-green-input'})
$r51VS='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
$r51Module=Join-Path $r51VS 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll'
Import-Module $r51Module
Enter-VsDevShell -VsInstallPath $r51VS -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'|Out-Null
$r51VersionFile=Join-Path $r51VS 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt'
$r51Version=(Get-Content -LiteralPath $r51VersionFile -Raw).Trim()
$r51Tools=Join-Path $r51VS ('VC/Tools/MSVC/'+$r51Version+'/bin/Hostx64/x64')
$r51Compiler=Join-Path $r51Tools 'cl.exe';$r51Linker=Join-Path $r51Tools 'link.exe'
$r51Mode=if($Cpp){'cpp'}else{'c'};$r51Stage=if($Red){'red'}else{'green'}
$r51Build=Join-Path $r51Own ('build-host-'+$r51Stage+'-'+$r51Mode+'-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $r51Build|Out-Null
$r51Exe=Join-Path $r51Build 'offline-runtime-layout.exe'
$r51Source=Join-Path $r51Input 'runtime_memory_layout.c';$r51Header=Join-Path $r51Input 'runtime_memory_layout.h';$r51Fixture=Join-Path $r51Own 'test_runtime_memory.c'
$r51Guard=@($r51Source,$r51Header,$r51Fixture,$PSCommandPath,$r51Module,$r51VersionFile,$r51Compiler,$r51Linker,(Join-Path $r51Own 'static-evidence.json'))
$r51Before=@{};foreach($q in $r51Guard){$r51Before[$q]=(Get-FileHash -LiteralPath $q -Algorithm SHA256).Hash.ToLowerInvariant()}
$r51Flags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+$r51Input),('/Fo'+$r51Build+'\'))
$r51Flags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$r51Compile=@(& $r51Compiler @r51Flags $r51Source $r51Fixture ('/Fe'+$r51Exe) /link /INCREMENTAL:NO)
$r51CompileExit=$LASTEXITCODE;if($r51CompileExit -ne 0){throw ('Host checker compilation failed: '+($r51Compile -join ' '))}
$r51Lines=@(& $r51Exe);$r51Exit=$LASTEXITCODE
$r51Results=@($r51Lines|Where-Object{$_ -like 'R51_MEMORY_RESULT *'});if($r51Results.Count -ne 1){throw 'Missing complete checker result'}
$r51Result=$r51Results[0].Substring('R51_MEMORY_RESULT '.Length)|ConvertFrom-Json
$r51PE=[IO.File]::ReadAllBytes($r51Exe);$r51PEOffset=[BitConverter]::ToInt32($r51PE,60);$r51Machine=[BitConverter]::ToUInt16($r51PE,$r51PEOffset+4)
if($r51Machine -ne 0x8664){throw 'Expected x64 authored host checker'}
foreach($q in $r51Before.Keys){if((Get-FileHash -LiteralPath $q -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r51Before[$q]){throw 'Host proof input changed'}}
[pscustomobject]@{schema='R51-independent-Runtime-host-checker';pass=($r51Exit -eq 0 -and $r51Result.passed);expected_red=[bool]$Red;mode=$r51Mode;actual_exit_code=$r51Exit;compile_exit_code=$r51CompileExit;result=$r51Result;failure_examples=@($r51Lines|Where-Object{$_ -like 'FAIL *'}|Select-Object -First 12);source_tool_sha256=$r51Before;guards_unchanged=$true;compiler=$r51Compiler;compiler_sha256=(Get-FileHash -LiteralPath $r51Compiler -Algorithm SHA256).Hash.ToLowerInvariant();linker=$r51Linker;linker_sha256=(Get-FileHash -LiteralPath $r51Linker -Algorithm SHA256).Hash.ToLowerInvariant();flags=$r51Flags;exe=$r51Exe;exe_sha256=(Get-FileHash -LiteralPath $r51Exe -Algorithm SHA256).Hash.ToLowerInvariant();exe_bytes=(Get-Item -LiteralPath $r51Exe).Length;exe_machine=$r51Machine;authored_host_checker_executed=$true;original_code_treated_as_data_only=$true;original_executed=$false;authored_target_executed=$false;emulation=$false;initialized_data_or_table_payload_read=$false;network=$false;hardware=$false;operation_on_device=$false}|ConvertTo-Json -Depth 8 -Compress
exit $r51Exit

