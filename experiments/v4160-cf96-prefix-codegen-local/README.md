# CF96 offline RV32 C codegen diagnostic

From the repository root, with Python 3 and the existing NDK clang used by `experiments/v4160-d048-formal-profile-local/probe.py`:

```text
python -I -B experiments/v4160-cf96-prefix-codegen-local/probe.py
python -I -B -O experiments/v4160-cf96-prefix-codegen-local/probe.py
```

Both commands deliberately exit **2**, even when the bounded diagnostic completes: `INCOMPLETE_FAIL_CLOSED` and `passed: false` are not a byte-identical build claim. `checks_completed` distinguishes successful observation from handled input, compiler, or ELF errors; unexpected exceptions can still produce a traceback. Compiler argv, exit status and output are printed as JSON on normal subprocess completion; timeout reports do not retain partial output. The compiler binary is SHA-256 checked; `TSL9_NDK_BIN` may select another directory containing the same pinned `clang.exe`. No tool is downloaded or installed. Inputs, including model C/header, manifest, existing bounded ELF reader, and whole reference image, are hash-pinned in the script. The subprocess receives a restricted environment, but compiler resource headers, DLLs and OS dependencies are not pinned, and checking the compiler before execution does not prevent replacement races. Hashes establish identity, not provenance. Temporary source copies and object files are cleaned up using the system temporary directory, which may be configured inside the checkout.

The ordered `code_profiles.queue-consumer-a0-a5.c` manifest flags are passed unchanged, with `--no-default-config` added to prevent Clang's automatic configuration loading and `-c`, the temporary source path, and `-o` appended. This extra driver flag makes the invocation a controlled diagnostic, not an exact reproduction of the formal command. The script compiles the original pure C host model without a wrapper, explicit mutant define, linker, or target execution; unpinned resource headers could nevertheless affect preprocessing. It reads `cf96_prefix` from an allocated, executable, uncompressed ELF32 RISC-V ET_REL function section and rejects any relocation targeting that section, without attempting to validate relocation extents. The reference is the pinned 76,800-byte decoded BIN, linear base `0x8000`, 50 bytes at `[0xcf96,0xcfc8)`. The JSON reports raw bytes and lengths, but does not report an equivalence comparison because placement and ABI are not comparable.

Pinned data input reads are limited to 2 MiB per file and the post-compiler object read to 1 MiB; oversized files are rejected after at most one byte beyond the limit is read. The separately streamed compiler hash is not subject to a total byte or time limit. The 60-second subprocess timeout is not a resource sandbox: captured compiler output, compiler disk use, parser amplification and descendant processes are not bounded. Run only with trusted local inputs and tools; the hashes do not prevent replacement races.

## Guard tests

Run `python -B -m unittest discover -s experiments/v4160-cf96-prefix-codegen-local -p test_probe.py` and repeat with `python -B -O`. The object boundary and section-flag orchestration cases use a mocked ELF reader: they do not validate real ELF parsing, relocation handling, or symbol extents. The separate compiler diagnostic above exercises the pinned reader on the generated object, not malformed ELF fixtures.

## Local observation

Before adding `--no-default-config`, both commands on this machine completed the bounded checks, clang exited 0 with empty stdout/stderr, and the probes exited 2. This is a historical observation, not a receipt for the current invocation. The full exact compiler argv, including temporary path, was printed by the probe. The historical first command used `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe`, the ordered manifest flags, then `-c C:\Users\locky\AppData\Local\Temp\tsl9-cf96-codegen-1m67naer\model.c -o C:\Users\locky\AppData\Local\Temp\tsl9-cf96-codegen-1m67naer\model.o`.

- Reference (50 bytes): `411122c42a840345550006c697f7ff1f83c727fa15816384a70497f7ff1f238aa7f883c7410efd1793f7f70f0d476366f706`
- Whole function object (46 bytes): `ae868345550003c5060095816314b500014582802380b600034506007d151375f50f1335450009463305a6408280`
- Historically 2 of the 46 overlapping same-offset bytes matched; this is not an instruction alignment or semantic metric. No relocations targeted the function section in that object.

The model returns an abstract `cf96_result` with an edge and value. Its C return ABI and entry/exit are not the original target prefix's register/continuation interface. This object has **not** been linked at `0xcf96`, and the comparison is not in-place linked evidence; even absence of section relocations here does not establish original placement, control-flow or ABI equivalence. It neither proves nor disproves the separately bounded host behavior model. No firmware was executed, emulated or flashed.
