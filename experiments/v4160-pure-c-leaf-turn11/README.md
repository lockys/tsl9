# V4.1.60 leaf 0xd048: offline pure C probe

The formal `src/native/receive/state_leaf_reads.c` entry `[0xd048,0xd052)` statically reads a byte at `0x2000bf45` and returns it. This entry was selected after searching prior pure-C experiments; this is not an exhaustive historical provenance claim. The pinned 76800-byte BIN (base `0x8000`) supplies all ten reference bytes `17f5ff1f0345d5ef8280`. No BIN bytes are supplied to the compiler.

`leaf.c` is ordinary ISO C11, also compiled as C++17, without asm or attributes. The integer-to-pointer conversion, readable volatile object, target ABI and absence of faults are assumptions, not proven hardware behavior. Absolute address is a diagnostic interpretation of the formal instructions, **not formal source provenance** or a proof of equivalence. This experiment does not change formal source.

Run from repository root with Python 3 and the Android NDK 27.1 tool paths in `verify.py`:

```
python -B experiments/v4160-pure-c-leaf-turn11/verify.py
python -OB experiments/v4160-pure-c-leaf-turn11/verify.py
```

Both local runs exited 1 with `local_matches: [false, false]` and global `passed: false`. Actual clang PIC C11 and C++17 objects are linked by LLD with no relaxation at the original address. Both entire RX mapped sections were `37c50020034555f48280`, not the reference. The parser checks object and linked section flags, mapping symbols, section bounds, original address, unique nonoverlapping RX file/physical/virtual load mapping and no additional allocated section; complete section bytes are compared. Actual ELF mutations test those checks and section content. The address-shifted semantic negative is separately compiled and linked in each language and must change actual linked bytes. These checks are not an independent behavioral oracle.

`witness.c` is a separate diagnostic: actual PIC object `R_RISCV_GOT_HI20` relocation against an external byte is linked twice with different absolute linker symbol values; the actual linked GOT dumps must differ. This verifies relocation sensitivity, not the provenance or semantics of the candidate. It does not enter the original-address candidate comparison.

Candidate, witness, formal source and BIN have local SHA-256 regression pins; compiler/linker and inspection tool versions and hashes, Python, commands, environment, actual sections, maps and disassemblies are printed, and inputs and tools are rechecked for changes. Pins and observations are local, not independent trust anchors. Tool processes use a restricted environment; this is not a sandbox. Temporary files are cleaned. The parser targets locally generated ELF, not arbitrary adversarial input. No target code, simulator or hardware is executed; only host compiler/linker and inspection tools run. Global false and exit 1 are intentional even if bounded checks succeed; inspect diagnostics to distinguish errors.
