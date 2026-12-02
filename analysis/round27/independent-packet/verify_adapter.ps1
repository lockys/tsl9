param([switch]$Cpp)
$ErrorActionPreference='Stop'
$packetRoot=$PSScriptRoot
$packetModel=Join-Path (Split-Path -Parent $packetRoot) 'model-root/experiments/tsl9-contract-model'
$packetVs='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module (Join-Path $packetVs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $packetVs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$packetVersion=(Get-Content -LiteralPath (Join-Path $packetVs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
$packetCl=Join-Path $packetVs ('VC\Tools\MSVC\'+$packetVersion+'\bin\Hostx64\x64\cl.exe')
$packetMode=if($Cpp){'cpp'}else{'c'}
$packetBuild=Join-Path $packetRoot ('adapter-build-'+$packetMode)
New-Item -ItemType Directory -Path $packetBuild -Force | Out-Null
$packetFlags=@('/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS',('/I'+(Join-Path $packetModel 'src')),('/Fo'+$packetBuild+'\'))
$packetFlags+=if($Cpp){@('/TP','/std:c++17')}else{@('/TC','/std:c11')}
$packetExe=Join-Path $packetBuild ('test-adapter-'+[Guid]::NewGuid().ToString('N')+'.exe')
$packetSources=@((Join-Path $packetModel 'src/general_deep.c'),(Join-Path $packetModel 'src/report_packet.c'),(Join-Path $packetRoot 'test_adapter.c'))
$packetBefore=@{}
$packetQueue=[Collections.Generic.Queue[string]]::new()
foreach($packetPath in $packetSources+@($PSCommandPath)){$packetQueue.Enqueue($packetPath)}
while($packetQueue.Count){
 $packetPath=[IO.Path]::GetFullPath($packetQueue.Dequeue())
 if($packetBefore.ContainsKey($packetPath)){continue}
 $packetBefore[$packetPath]=(Get-FileHash -LiteralPath $packetPath -Algorithm SHA256).Hash.ToLowerInvariant()
 if([IO.Path]::GetExtension($packetPath) -in @('.c','.h')){
  $packetText=Get-Content -LiteralPath $packetPath -Raw
  foreach($packetMatch in [regex]::Matches($packetText,'(?m)^\s*#include\s+"([^"]+)"')){
   $packetInclude=Join-Path (Split-Path -Parent $packetPath) $packetMatch.Groups[1].Value
   if(-not(Test-Path -LiteralPath $packetInclude)){$packetInclude=Join-Path (Join-Path $packetModel 'src') $packetMatch.Groups[1].Value}
   $packetQueue.Enqueue($packetInclude)
  }
 }
}
& $packetCl @packetFlags @packetSources ('/Fe'+$packetExe) /link /INCREMENTAL:NO
if($LASTEXITCODE -ne 0){throw 'Independent packet adapter compilation failed'}
$packetLines=@(& $packetExe);$packetExit=$LASTEXITCODE
foreach($packetPath in $packetBefore.Keys){if((Get-FileHash -LiteralPath $packetPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $packetBefore[$packetPath]){throw 'Independent packet source changed during test'}}
$packetStdout=[Text.Encoding]::UTF8.GetBytes(($packetLines -join "`n")+"`n")
$packetHash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($packetStdout)).Replace('-','').ToLowerInvariant()
[pscustomobject]@{suite=('independent-packet-adapter-'+$packetMode);exit_code=$packetExit;summary=@($packetLines | Where-Object {$_ -like 'INDEPENDENT_PACKET_ADAPTER_RESULT*'});failure_examples=@($packetLines | Where-Object {$_ -like 'FAIL*'} | Select-Object -First 12);stdout_sha256=$packetHash;exe=$packetExe;exe_sha256=(Get-FileHash -LiteralPath $packetExe -Algorithm SHA256).Hash.ToLowerInvariant();compiler=$packetCl;compiler_sha256=(Get-FileHash -LiteralPath $packetCl -Algorithm SHA256).Hash.ToLowerInvariant();flags=$packetFlags;source_sha256=$packetBefore;original_executed=$false;network=$false;hardware=$false}|ConvertTo-Json -Depth 5 -Compress
exit $packetExit
