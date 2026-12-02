# Turn 57: in-memory parser projection

Optional, read-only projection: independent copy of the turn 55 exact-position diff algorithm, with the entire proposal, both input scripts and both resulting scripts SHA-256 pinned. The helper itself is independent Python code, not an imported turn 55 dependency. It snapshots its own source, the patch and both installed inputs before and after; equal snapshots cannot exclude transient changes. It accepts no arguments or additional inputs. It uses only Python's standard library and writes no files. Launch with `-I -B` to isolate Python from environment/user modules and avoid bytecode. The interpreter, its standard library and the initially executing helper are trusted; this is not authentication of the runtime or protection against a maliciously replaced helper. UTF-8 BOM is removed when decoding for the parser; CRLF remains intact.

On complete local success one JSON object contains `projection` (two strings), pre/post hashes, and projected hashes; exit is 0. Any detected failure returns only fixed false status fields and exit 1, never projected content. `passed` and `global_passed` remain false even on local success. Do not treat a parser result as runtime safety, control-flow proof, installation, or global success.

## PowerShell harness pipeline

From the repository root, pass the following exact script to the harness `functions.powershell` tool. It pipes JSON directly from indexed Python, requires a successful exit and local status, then uses only `Parser.ParseInput` on the strings. It does not write or execute generated source. Results are emitted only after both parses complete; parser diagnostics are counted, not executed or printed as source.

```powershell
$ErrorActionPreference = 'Stop'
$result = & 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -I -B 'experiments/v4160-index-parser-projection-turn57/projection.py' | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $null -eq $result -or $result.local_apply -ne $true -or $result.global_passed -ne $false) { throw 'Projection failed' }
$names = @('skills/scripts/lib/ToolDiscovery.ps1', 'skills/scripts/refresh-tool-index.ps1')
$counts = @()
foreach ($name in $names) {
    $property = $result.projection.PSObject.Properties[$name]
    if ($null -eq $property -or $property.Value -isnot [string]) { throw 'Missing projection' }
    $tokens = $null
    $errors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseInput($property.Value, [ref]$tokens, [ref]$errors)
    $counts += [pscustomobject]@{ name = $name; parseErrors = @($errors).Count }
}
if (@($counts | Where-Object { $_.parseErrors -ne 0 }).Count -ne 0) { throw 'PowerShell parse failed' }
$counts
```

## Synthetic verification

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -I -B experiments/v4160-index-parser-projection-turn57/test_projection.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -I -B -O experiments/v4160-index-parser-projection-turn57/test_projection.py
```

The tests exercise strict diff rejection, missing input, post-read drift, unsupported arguments, unexpected input keys, and both real CLI modes. Separate temporary-file tests use the real patch application and hashing to reject a patch hash mismatch, an original input pin mismatch, and invalid projected UTF-8 (with matching patch and projection hashes). Each checks the failure exit and absence of projection; a valid baseline succeeds. No PowerShell is run by the tests.
