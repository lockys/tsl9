# Offline mapping-symbol origin experiment

This experiment is observational, not an approval gate. It returns exit 1 even when observations complete. It never executes RISC-V objects or connects to a device. Run `python -B experiment.py` from any directory; stdout is JSON. Tests: `python -B test_experiment.py` and `python -B -O test_experiment.py`. The experiment itself also runs under `-O`. Runtime files are directed to a unique directory under Python's system-selected temporary directory, checked against the repository and protected inputs. JSON includes hashes, compiler flags, linker key arguments, tool versions, every mapping symbol and its ordinal, section index/name, value, size, info and other, plus relevant section headers. Paths and tool error output are intentionally not emitted. The helper is hash-checked before executing the exact checked bytes; inputs, tools and six baseline objects are pinned, and inputs and baseline objects are rechecked afterwards. The baseline hashes match prior aggregate and owner receipts; they establish byte identity, not independently authenticated build provenance. The child environment allows only Windows system-root variables and explicitly redirects TEMP, TMP and TMPDIR. Python's temp selection can itself be influenced by the invoking environment; unsafe overlap fails closed. Toolchain headers, system libraries and the operating system are not pinned, and environment filtering is not an OS sandbox: it cannot guarantee confinement against a malicious tool or concurrent path replacement. Baseline checks do not eliminate time-of-check/time-of-use races. Environment-dependent path initialization is inside the JSON failure handler; a missing LOCALAPPDATA produces a sanitized failure. Interpreter startup and other module-level initialization errors occur before the handler; the parser and tool files are checked before use but not loaded atomically with their checks. Failure tests use the existing pinned inputs with mocked subprocesses, not fully isolated input fixtures.

Before serialization, every output key and value is recursively checked against a restrictive character whitelist; only the two fixed baseline relative labels, the fixed scope text, special section markers, and the exact public LLVM URL are exceptions. Unrecognized characters, path separators, drive colons, or unsupported value types anywhere cause a fixed failure report with no partial evidence. This may reject otherwise valid tool versions or ELF section names rather than alter evidence. Fixed baseline labels are identifiers, not emitted absolute local paths. This is an output policy, not a filesystem sandbox.

## Observations from this run

Clang 18.0.2 (Android 12285214, r522817b), LLD 18.0.2. Both C and C++ yielded the same counts below; each row is total mapping symbols / `.comment` / `.riscv.attributes` / ABS:

| Stage | Counts |
|---|---|
| fresh owner | 114 / 1 / 1 / 0 |
| fresh split | 113 / 1 / 1 / 0 |
| fresh leaf | 3 / 1 / 1 / 0 |
| owner single link | 114 / 1 / 0 / 1 |
| split single link | 113 / 1 / 0 / 1 |
| leaf single link | 3 / 1 / 0 / 1 |
| split + leaf, either order | 116 / 2 / 0 / 2 |
| baseline owner | 114 / 1 / 1 / 0 |
| baseline aggregate and baseline alias, C | 6607 / 140 / 0 / 140 |
| baseline aggregate and baseline alias, C++ | 6612 / 140 / 0 / 140 |

Fresh and baseline owner mapping projections matched. Relative to single-linked owner, split + leaf adds one `.comment` `$d` and one ABS `$d`, besides the expected target `$x` section-name difference. Reversing input order leaves this normalized mapping multiset unchanged; it does not establish individual symbol identity.

Two object-level negative controls each zeroed the name field of precisely one leaf metadata mapping symbol, leaving the remaining bytes unchanged. After single-object linking, removing the `.comment` mapping name removed one output `.comment` `$d`; removing the attributes mapping name removed one output ABS `$d`. Five synthetic multiset mutations (missing, duplicate, wrong section, wrong value, wrong kind) were detected. Normal and optimized Python tests include missing-LOCALAPPDATA subprocess checks in both interpreter modes, plus helper, tool, baseline and cleanup failure checks. Normal and optimized experiment runs both completed with `OBSERVED_NOT_APPROVAL`, exit 1.

## Interpretation and limits

The single-object observations and targeted name-field controls strongly support the hypothesis that the extra leaf compilation unit contributes a `.comment` mapping and an attributes mapping that LLD represents as ABS. This does not prove general linker behavior or individual identity for indistinguishable mappings. The full candidate aggregate and its alias stage were not rebuilt in this experiment; the previously observed aggregate delta is separate historical evidence, not independently revalidated here. Baseline aggregate and alias were inspected read-only. Aggregate addrsig identity remains unresolved. No conclusion is made about placed firmware, runtime ABI, or real devices; strict gate remains unchanged and fail-closed.
