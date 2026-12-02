# Fresh TX boundary inventory — diagnostic only

Offline diagnostic only: not a placed full graph, integration proof, firmware, or a flashable image. The script builds in temporary directories and checks before/after hashes for enumerated inputs only. It does not monitor all files, additions, the Git index, or transient writes, and the hash check does not prevent modification. The snapshot is not a complete dependency closure or trusted provenance. No hardware is used.

## Reproduce (Windows PowerShell)

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -B experiments/v4160-fresh-tx-boundary-inventory-next/test_inventory.py
& $py -B -O experiments/v4160-fresh-tx-boundary-inventory-next/test_inventory.py
$report = Join-Path $env:TEMP ('v4160-boundary-' + [guid]::NewGuid().ToString() + '.json')
# CreateNew fails rather than overwriting an existing file.
$stream = [System.IO.File]::Open($report, 'CreateNew', 'Write', 'None')
try {
    $writer = [System.IO.StreamWriter]::new($stream)
    try { & $py -B experiments/v4160-fresh-tx-boundary-inventory-next/inventory.py | ForEach-Object { $writer.WriteLine($_) } }
    finally { $writer.Dispose() }
} finally { $stream.Dispose() }
```

The tool directory is specified in `inventory.py`. Builds and intermediate objects use automatically cleaned temporary directories. Dependency initialization, build and check exceptions produce `INCOMPLETE_FAIL_CLOSED` JSON and a nonzero exit; process termination and failures before Python runs are not covered. `FRESH_OBJECT_INVENTORY_ONLY` means the inventory completed, not integration: `passed` remains false.

For each fresh C/C++ stock object the report includes section-based inbound, same-section and cross-TX-section internal, and outgoing records. Name-based and section-based inbound records are checked as multisets of complete identities. Same section does not prove semantic ownership. All candidate relocation records are included with structural section classification; undefined and special targets and effective relocation semantics are unknown. Candidate-alias aggregate relocations are not inspected.

Every parsed relocation in every inventoried fragment is retained individually, including duplicates, unnamed symbols and names matching neither set, with all parsed fields and separate `matches_witness_name` and `matches_tx_symbol_name` flags. These flags describe name equality only, not a resolved target. No relocation type is currently interpreted: effective target and TX membership are explicitly unknown for matched and unmatched records alike, including boundary-crossing addends. Witness addresses are not provider ownership proof. Fixed-offset branches, indirect references and unrepresented references may still hide dependencies. Stock, candidate and fragments are inventoried separately, not a combined placed or complete dependency graph; candidate-alias aggregate relocations are not inspected. No ABI, runtime, flashability, or complete transitive provenance is established.
