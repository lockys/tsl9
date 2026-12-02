# Turn 58: bounded index-consumer compatibility survey

**Result: no confirmed actionable compatibility break in a found consumer.** Three literal-reference files are index producers, not identified readers. There is an actionable *potential* risk for unknown strict-schema or truthiness-based consumers, but no evidence here that one exists or runs. Do not interpret the synthetic model as a real consumer failure.

## Scope and inventory

`manifest.json` is the exact 27-file inventory: every regular file under `C:\Users\locky\.agents\reverse-skill` with a path component exactly `scripts`, including non-script files and both `skills` and `kali`, recursively, as enumerated by pathlib. SHA-256 pins each file. The turn 55 patch is separately pinned. `survey.py` pins the manifest, snapshots all enumerated bytes and its own source/manifest/patch twice, rejects file additions, deletions, content changes, drift, unexpected literal hit sets, and arguments. Byte-equal snapshots do not rule out transient changes; Python, its standard library, the initial scanner and filesystem are trusted. Symlink traversal and other filesystem visibility depend on pathlib/runtime. Scanner is a case-insensitive ASCII byte search for the contiguous literal `tool-index.json`, not a parser or data-flow analysis.

Exact hits and analysis (line numbers are from pinned files):

- `kali/scripts/refresh-tool-index.sh:4,12`: comment and default output name; lines 116–160 write JSON to `OUTPUT_JSON` via jq or echo. This is a producer, not a reader of the index.
- `skills/scripts/refresh-tool-index.sh:7,16`: comment and default output name; final Python heredoc writes `output_json`. Earlier Python reads manifest, MCP config and temporary records, not this index. Producer, not an index consumer.
- `skills/scripts/refresh-tool-index.ps1:17`: default output name; lines 163–164 serialize and write `$jsonPayload` to `$OutputJson`. Producer, not an index consumer. Turn 55 changes this producer, but only in a proposal, not installed here.

No literal-hit consumer was found. This does **not** prove absence of consumers: dynamic concatenation, indirect path passing, aliases, nonliteral paths, files outside the bounded tree, external programs, runtime behavior and generated code are unproven. A case-insensitive literal match itself is not proof of a read.

## Proposal compatibility model

Turn 55 adds `ready`, `service_online`, `mcp_registered`, `capability_probed` to each `tools` row, and root `capabilities_skipped`/`versions_skipped`. With `-NoCapabilityProbes`, the first three are null and `capability_probed` false; otherwise values come from the report. Existing `capabilities` rows already have similarly named fields; these are **different locations**. When probes are skipped, proposal also produces an empty capabilities list. No candidate is executed and serialization/runtime outcomes are not verified here.

Synthetic strict exact-key validation rejects the extra row properties, while a permissive reader need not. A truthiness check collapses null (not probed) to false (negative), while explicit null and `capability_probed` distinguish them. These are concrete compatibility hazards **if such consumers exist**; they are not demonstrated defects in any identified consumer. Before deployment, inventory actual downstream integrations and agree on additive-field policy and tri-state semantics; preserve unknown rather than treating it as a failed probe.

## Verification

Run from repository root using the indexed Python, with no bytecode output:

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -I -B experiments/v4160-index-consumer-compat-survey-turn58/test_survey.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -I -B -O experiments/v4160-index-consumer-compat-survey-turn58/test_survey.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -I -B experiments/v4160-index-consumer-compat-survey-turn58/survey.py
```

Both test modes passed five tests. Tests cover add/delete/content/drift/patch/pin mutations, manifest guard, unsupported CLI arguments, both CLI optimization modes, and synthetic compatibility behavior. Mocked entry-point tests check independent pre/post source and inventory read attempts, including failures and drift, and verify fail-closed JSON without partial inventory. The scanner intentionally exits 1 even on `local_inventory: true`; `passed` and `global_passed` always remain false. On failure it emits no partial inventory. No installed script, service, target or compiler is executed, and no installed file is edited. No claim of global closure or operational safety is made.
