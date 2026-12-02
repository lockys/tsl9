param([Parameter(Mandatory=$true)][string]$SourceRoot,[switch]$Cpp,[switch]$Bridge,[ValidateSet('None','Core','Actions','Freestanding')][string]$PublicSuite='None')
$ErrorActionPreference='Stop'
$checkRoot=$PSScriptRoot
$codeRoot=(Resolve-Path -LiteralPath $SourceRoot).Path
$checkVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $checkVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $checkVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$checkVersion=(Get-Content -LiteralPath (Join-Path $checkVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$checkCl=Join-Path $checkVs ('VC\Tools\MSVC\'+$checkVersion+'\bin\Hostx64\x64\cl.exe')
$checkMode=if($Cpp){'cpp'}else{'c'}
if($Bridge){$checkMode+='-bridge'}
if($PublicSuite -ne 'None'){$checkMode+='-public-'+$PublicSuite.ToLowerInvariant()}
$checkBuild=Join-Path $checkRoot ('build-'+$checkMode)
New-Item -ItemType Directory -Path $checkBuild -Force | Out-Null
$checkSources=@((Join-Path $codeRoot 'src\dnd_actions.c'))
if($PublicSuite -ne 'None'){
 if($PublicSuite -ne 'Freestanding'){
  $checkNames=@('model','feature','boot_ram','general_ble','general_helpers','boot_startup','rom_candidate','rom_kernel','ram_bridge','native_callbacks','general_deep','general_reports','flash_page','spi_can','can_receive')
  $checkSources+=@($checkNames | ForEach-Object {Join-Path $codeRoot ('src\'+$_+'.c')})
 }
 $checkSources+=Join-Path $codeRoot ('tests\test_dnd_'+$PublicSuite.ToLowerInvariant()+'.c')
}elseif($Bridge){$checkSources+=@((Join-Path $codeRoot 'src\general_helpers.c'),(Join-Path $checkRoot 'test_independent_bridge.c'))}
else{$checkSources+=Join-Path $checkRoot 'test_independent_core.c'}
$checkInputs=$checkSources+@((Get-ChildItem -LiteralPath (Join-Path $codeRoot 'src') -Filter '*.h' | ForEach-Object FullName)) + @($PSCommandPath)
$checkBefore=@{};foreach($checkInput in $checkInputs){$checkBefore[$checkInput]=(Get-FileHash -LiteralPath $checkInput -Algorithm SHA256).Hash.ToLowerInvariant()}
$checkFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $codeRoot 'src')),('/Fo'+$checkBuild+'\'))
$checkFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$checkExe=Join-Path $checkBuild ('independent-core-'+[Guid]::NewGuid().ToString('N')+'.exe')
& $checkCl @checkFlags @checkSources ('/Fe'+$checkExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent core compile failed'}
$checkLines=@(& $checkExe);$checkExit=$LASTEXITCODE
foreach($checkInput in $checkBefore.Keys){if((Get-FileHash -LiteralPath $checkInput -Algorithm SHA256).Hash.ToLowerInvariant() -ne $checkBefore[$checkInput]){throw 'Independent test input changed during execution'}}
$checkReceipt=[pscustomobject]@{
 suite=('r25-independent-core-'+$checkMode);exit_code=$checkExit
 summary=@($checkLines | Where-Object {$_ -like '*_RESULT*'})
 failures=@($checkLines | Where-Object {$_ -like 'FAIL*'} | Select-Object -First 20)
 exe=$checkExe;exe_sha256=(Get-FileHash -LiteralPath $checkExe -Algorithm SHA256).Hash.ToLowerInvariant()
 source_sha256=$checkBefore;compiler=$checkCl;flags=$checkFlags
 original_executed=$false;network=$false;hardware=$false
}
$checkReceipt | ConvertTo-Json -Depth 5 -Compress
exit $checkExit
