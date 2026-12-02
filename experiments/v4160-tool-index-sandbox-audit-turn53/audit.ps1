[Console]::Error.WriteLine('DISABLED: sandbox audit is not reliable or approved after review; do not run.')
exit 1

$ErrorActionPreference = 'Stop'
$root = 'C:\Users\locky\.agents\reverse-skill'
$patch = Join-Path $PSScriptRoot '..\v4160-tool-index-proposal-turn52\proposal.patch'
$relative = @('skills/scripts/lib/ToolDiscovery.ps1', 'skills/scripts/refresh-tool-index.ps1')
$watched = @($relative | ForEach-Object { Join-Path $root $_ }) + @((Join-Path $root 'skills/tool-index.md'), $patch)
$before = @{}
foreach ($file in $watched) { $before[$file] = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash; Write-Host "BEFORE $($before[$file]) $file" }
$temp = Join-Path ([IO.Path]::GetTempPath()) ('tool-index-audit-' + [guid]::NewGuid().ToString('N'))
$failed = $false
try {
    [IO.Directory]::CreateDirectory($temp) | Out-Null
    Write-Host "SANDBOX $temp"
    foreach ($name in $relative) {
        $dest = Join-Path $temp $name
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest)) | Out-Null
        [IO.File]::Copy((Join-Path $root $name), $dest, $false)
        if ((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $before[(Join-Path $root $name)]) { throw "Copy mismatch: $name" }
    }
    # Ignore host Git configuration, and prevent Git from discovering a parent repository.
    $env:GIT_CONFIG_NOSYSTEM = '1'
    $env:GIT_CONFIG_GLOBAL = [IO.Path]::GetTempPath() + 'nonexistent-git-config-' + [guid]::NewGuid().ToString('N')
    $env:GIT_CEILING_DIRECTORIES = [IO.Path]::GetDirectoryName($temp)
    & git -C $temp -c core.autocrlf=false apply --ignore-space-change --whitespace=nowarn (Resolve-Path -LiteralPath $patch).ProviderPath
    if ($LASTEXITCODE -ne 0) { throw "git apply failed: $LASTEXITCODE" }
    Write-Host 'APPLY OK'
    foreach ($name in $relative) {
        $file = Join-Path $temp $name
        $tokens = $null; $errors = $null
        $null = [System.Management.Automation.Language.Parser]::ParseFile($file, [ref]$tokens, [ref]$errors)
        Write-Host "PARSE $name errors=$(@($errors).Count) sha256=$((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash)"
        foreach ($e in $errors) { Write-Host $e.ToString() }
        if (@($errors).Count -ne 0) { $failed = $true }
    }
} catch { $failed = $true; Write-Host "ERROR $_" }
finally {
    foreach ($file in $watched) {
        try {
            $after = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
            Write-Host "AFTER  $after $file"
            if ($after -ne $before[$file]) { $failed = $true; Write-Host "MODIFIED $file" }
        } catch { $failed = $true; Write-Host "HASH ERROR $file $_" }
    }
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
if ($failed) { exit 1 }
