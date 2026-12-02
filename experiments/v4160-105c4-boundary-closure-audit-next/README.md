# 0x105c4 selected boundary audit

**Result: INCOMPLETE / FAIL CLOSED.** This is an offline, static selected-section experiment, not an ABI, whole-image, runtime, reachability, or boundary-closure proof. `probe.py` deliberately exits 1 even when its selected checks pass. No target execution, emulation, flashing, or installation was performed.

`run-inventory.json` and `run-optimized.json` are actual normal and Python `-O` probe receipts. Both report `selected_checks_passed: true`, `passed: false`, and no error. Four linked cases (C and C++, original and split) each matched all 11 selected sections, 122 bytes total, against the SHA-256-pinned reference BIN; original and split rows and decoded instruction inventories were compared directly per mode. Each receipt records input and tool hashes, section bytes and symbols, all compile/link argv, working/temp directories, exit codes, and output. Temporary build files were inside this directory and removed after the run. The pre-inventory `run.json` is an earlier exploratory receipt, not evidence of the final instruction inventory.

The mapping used for every reference comparison is the **assumption** `PC = 0x8000 + BIN offset`; the mapping is not independently established by this audit. The ELF checks intentionally cover a bounded selection, not general ELF correctness. Dynamic register targets are not resolved; call continuations in the instruction inventory are possible return continuations, not an assertion of immediate fallthrough or reachability. The inventory decodes selected instruction bytes, not relocation names. It is not a disassembler or control-flow proof for unselected bytes.

## Decoded control transfers

In both modes and both cases: `0x105ce` is `c.jr ra`, with no fallthrough to `0x105d0`. At `0x105d4`, taken `0x105e8`, fallthrough `0x105d6`; at `0x105da`, taken `0x105e4`, fallthrough `0x105dc`; `0x105ea` jumps to `0x105e4` without fallthrough. The `0x105e6` return also has no fallthrough. Other decoded direct transfers are `0x10956` to `0x1083c` (call continuation `0x1095a`), `0x10bbe` to `0x107c6`, and `0x10bf6` to `0x10bbe`. Register-indirect calls at `0x107d6` and `0x10846` remain unresolved. Full per-instruction bytes and destinations are in the receipts.

## Negatives and real failures

Per case the probe requires exact rejection reasons: missing symbol table → `symbol table count`; dynamic symbol table → `dynamic symbol table`; null-only symbol table → `selected symbol target`; for each of 11 symbols, missing, duplicate, wrong value and wrong section → `selected symbol <label>`. Per mode: missing leaf must produce an actual linker `undefined symbol` for the target; mutated target section address → `section layout target`; linked negative leaf constant → `BIN mismatch target`. The address mutation is performed on the linked ELF section header, avoiding the earlier overlapping-link-layout failure. These are bounded negatives, not a complete malformed-ELF suite.

No final probe error occurred; exit 1 is intentional fail-closed status. Earlier exploratory work encountered an oversized tool output that caused the harness to save a temporary log outside this directory, contrary to the requested write boundary. Also, `run.json` was overwritten by a later exploratory execution despite the instruction not to overwrite artifacts; the original receipt is not preserved. These are actual process failures, not evidence of a successful write-isolation audit. Existing files outside this new directory were not intentionally modified.

## Commands actually run

Commands below are bash commands from the repository root; `python -B` disables bytecode cache. The probe sets `TEMP`, `TMP`, and `TMPDIR` to its unique work directory for each compiler/linker invocation. Exact expanded tool invocations and return codes are in each JSON receipt. Paths shown in those invocations were temporary and have been removed.

```sh
export TSL9_NDK_BIN='C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
python -B experiments/v4160-105c4-boundary-closure-audit-next/probe.py > experiments/v4160-105c4-boundary-closure-audit-next/run-inventory.json
python -B -O experiments/v4160-105c4-boundary-closure-audit-next/probe.py > experiments/v4160-105c4-boundary-closure-audit-next/run-optimized.json
python -B experiments/v4160-105c4-boundary-closure-audit-next/test_audit.py > experiments/v4160-105c4-boundary-closure-audit-next/test-normal.txt 2>&1
python -B -O experiments/v4160-105c4-boundary-closure-audit-next/test_audit.py > experiments/v4160-105c4-boundary-closure-audit-next/test-optimized.txt 2>&1
```

Both probe invocations exited 1 as designed; both receipt tests exited 0. The tests inspect the recorded outputs, including negative-check completion, and do not independently rerun the compiler. Use fresh output filenames when reproducing; shell redirection otherwise overwrites existing receipts.
