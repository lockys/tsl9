# Independent comparison-port review

PASS within the stated conditional semantic-port scope; no blocking findings.
Production sources and existing evidence were read only. This directory contains
the independent review, snapshot checker, and seal.

The raw 72-byte bodies match at main-reference flash `[0x406F2,0x4073A)` and
historical-reference flash `[0x406B2,0x406FA)`, mapped by their separately pinned
initialization evidence to linked RAM `[0x20000442,0x2000048A)`. The review records
all 23 instructions. Saved LLVM TableGen sources support interpreting halfword
`0x2294` as an unsigned byte load into a3 from a3 only under the explicitly selected
Xwchc profile. Standard r2's FLD decoding does not prove this profile on TSL9.

The C source preserves the observed sequence: read `0x4002420C`, clear it, execute
FENCE.I, then inspect null inputs and length. It reads the left byte before the
right byte, compares unsigned bytes, and increments unsigned 32-bit addresses and
index without inventing a wrap guard. Normal equality/null/zero-length return is
Boolean 1 after restore at RAM PC `0x2000045E`; mismatch returns 0 after restore at
`0x20000482`. There is no post-restore fence. This differs from ISO C memcmp's
ordering-value interface.

Unknown backend completion, an observation limit, or reaching the custom opcode
without a selected profile does not invent cleanup or a known result. On the
last path, the left-byte read at `0x20000474` has occurred; `last.pc` remains there
and `boundary_pc` identifies `0x20000478`. Null/zero-length paths do not reach that
opcode and can return normally with the profile unspecified. Backend unknowns
can include partial external effects; the supplied failure mocks stop before
their effects, so they are not exhaustive partial-effect testing. Stored result
fields are valid only when their corresponding known flags are set.

Both final receipts were hash-checked against all six current model files and
the actual host executables and RV32 objects. They report C11 and C++17 runs of
7 groups / 68,077 synthetic checks each. This reviewer did not rerun those
already-passing executables or invoke the producer. The earlier failed build is
not used as a passing receipt. Independent ELF parsing confirms ET_REL (1),
RISC-V (243), zero named undefined symbols, and exactly two defined global FUNC
exports: `mc_init` and `mc_compare`. The two objects are byte-identical:
`9afd5a321634f08bbdfaf3d9b33ae2a50b365fd1022a8158b21aeda0051cc045`.
These are the port's own API, not providers for original canonical symbols.

`check-review.py` rechecks the 18 pinned source inputs, full saved instruction
profile seal members, both source ranges, three deliberately mutated raw
snapshots, final receipts, source files, host artifact hashes, and actual ELF
fields. Its raw mutations test snapshot rejection, not production-C behavioral
mutation coverage. The source-to-raw semantic assessment is a manual review plus
the bounded host fixtures; it is not universal formal equivalence.

Run from any working directory with Python:

```powershell
python -B path/to/memcmp-port-review/check-review.py --check
```

The final `--check` recomputes the report, requires byte-equivalent JSON values,
then checks every sealed member's exact bytes/hash. No original firmware, RV32
object, emulator, device, network, or D destination is executed or changed.
Installed resident identity, original argument/return/clobber ABI, MMIO and IRQ
behavior remain unproved. V1.31 prefix matching is only the application's
conditional 21-byte gate; main V1.40 fails it. The original application's 31
canonical unresolved contracts remain open. No flashable BIN or OTA readiness
is produced.
