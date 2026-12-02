# 0x1059c shared-return pure-C experiment — mismatch

This isolated experiment follows `../v4160-next-c-leaf-turn4/` and the supplied researcher report. The new shapes read the tag once and carry its known-zero value to early returns after short-circuit volatile halfword reads; variant 1 uses a common `goto` return. Both differ from the earlier direct-boolean/constant-return source shapes. Variant 8 changes the final predicate to `end == 1` as a compiled semantic negative control. No assembly is used in the candidate.

Reference window `[0x1059c,0x105c4)` is the complete 40-byte interval established by the earlier static boundary analysis, not proof against all indirect entries. Reference bytes `8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf`; firmware length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, assumed base 0x8000. Formal owner and caller anchors are checked but not edited.

## Results

Both variants and both languages produced the same bytes as each other for a given optimization. C11 and C++17 `-Oz` produce 38 bytes, `-O1` 50 bytes, versus 40 reference bytes; all first differ at zero-based offset 1. This is a complete linked-section comparison, not a 40-byte prefix comparison. Thus neither variant matches, and no replacement is established. Full bytes, commands, tool versions and hashes are in `results-pinned.txt` and `results-pinned-opt.txt`. Earlier receipts `results.txt` and `results-opt.txt` predate the added hard-coded candidate hash check and are retained.

Run from repository root without redirecting over receipts:

```
python -B experiments/v4160-1059c-shared-return-local/verify.py
python -OB experiments/v4160-1059c-shared-return-local/verify.py
```

Both runs completed with exit 1 and `passed:false`, deliberately fail-closed. Each C11/C++17 and optimization combination separately compiled the semantic mutant and rejected it against variant 0, rejected a mutation of the actual linked ELF contents, rejected a truncated ELF, and accepted the original bytes against themselves. These are comparator/parser controls, not dynamic behavior proofs. The verifier checks original PC, ELF identity, section and load mapping, relocation restrictions, symbol and map ownership, and all linked section bytes. It pins candidate, firmware, formal owner, and NDK clang/LLD/readelf hashes, with before/after checks. Temporary build outputs are local and removed. The profile is C11/C++17 with `-pedantic-errors`, RV32IMAC_Zicsr ILP32, freestanding, no PIC, no stack protector, `-Oz` or `-O1`, and LLD `--no-relax`; exact commands are recorded. Hash checks and the ELF parser do not defend against hostile concurrent modification.

## Assumptions and limits

The recorded profile is a standalone ABI-oriented probe, **not** the formal `queue-consumer-a0-a5` build profile: it omits that profile's fixed-register constraints, machine-outliner setting and `-mno-relax`. The mismatch therefore does not establish code generation under the formal profile. The verifier itself and compiler resource headers, including `stdint.h`, were not pinned in the retained receipts; tool hashes alone do not establish all compiler inputs or authenticate historical execution.

The experimental `unsigned leaf(const volatile record *)` is not an established original prototype. The model requires a suitably aligned, valid, live `record` object, with C effective type or C++ object lifetime permitting these member accesses; 8-bit bytes, 16-bit `uint16_t`, and offsets 3, 4, 6, 8, 10 are compile-time checked. Actual target data type, alignment and caller/function-pointer ABI are unproved. Volatile sequencing and short-circuiting do not establish atomicity, synchronization, MMIO behavior, or freedom from data races. Attributes and C++ linkage are compiler placement/linkage extensions; computation is pure C. Static boundary and caller evidence is incomplete. This result makes no ABI, integration, runtime or whole-image claim. No target execution, emulation, flashing, installation or formal edits occurred.
