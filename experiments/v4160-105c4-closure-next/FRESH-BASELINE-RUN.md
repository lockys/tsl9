# Fresh stock baseline followed by 105c4 selected link

Offline run, 2026-11-16. A newly generated external temporary directory was used as the stock baseline; no old saved baseline was supplied. Commands, from repository root in PowerShell:

```powershell
$python = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$tools = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
$baseline = Join-Path $env:TEMP ('tsl9-fresh-105c4-' + [guid]::NewGuid().ToString('N'))
& $python -B scripts/verify-source-aggregate.py --tool-dir $tools --out $baseline --compact-map
if ($LASTEXITCODE -ne 0) { throw 'stock build failed' }
& $python -B experiments/v4160-105c4-closure-next/same_object_link.py --baseline $baseline
if ($LASTEXITCODE -ne 0) { throw 'conditional check failed' }
```

Observed stock build: `passed: true`, C and C++ each 140 fresh objects, 72 candidate aliases, 7 remaining undefined names; `flashable: false`. The following selected-link check returned `CONDITIONAL_SELECTED_LINK_PASS` with `passed: false` and `flashable: false`. In each language the baseline had 140 inputs and the candidate 141; the checked original/split/leaf were from the same closure compile and the baseline owner was checked byte-identical. The selected 6,278 sections / 73,672 bytes had zero differences against the original BIN under the BIN-offset-to-address assumption. Selected strict links still required six artificial witnesses and assumed GP `0x20004000`; no `PT_LOAD` existed. Two extra candidate symbol projections and nonempty unlinked aggregate addrsig differences remain.

This combines existing checks, not a new independent implementation. The other 139 baseline objects were freshly built but not covered by the three-object dependency survey; compiler, headers, tools and environment lack complete trust or provenance. The result does not establish runtime ABI, real device behavior, full-image reconstruction, or approval for integration or flashing. The baseline directory is an external temporary output, not a durable artifact or a requirement for reproducing this run.
