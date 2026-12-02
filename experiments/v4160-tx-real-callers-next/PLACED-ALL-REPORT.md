# All eight saved TX callers: synthetic co-placement

## Result

`placed_all.py` passed in both normal and optimized Python on the local Windows NDK toolchain. For each of the four identity-pinned saved aggregates (`NOT-FLASHABLE-candidate-aliases-c.o`, `NOT-FLASHABLE-candidate-aliases-cpp.o`, `NOT-FLASHABLE-unplaced-c.o`, and `NOT-FLASHABLE-unplaced-cpp.o`), one positive `ld.lld --no-undefined --no-relax` link simultaneously contains all eight extracted caller sections, the compiled split TX, and the conditional RAM provider. Each caller is placed at its original address, not individually linked in separate positive links.

The script checks the saved aggregate hash through the existing pinned survey, the complete eight selected-section relocation inventory and input bytes, and the projected sections and relocations. It verifies each output section's full bytes against the identity-pinned 76,800-byte original BIN (SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`). Both original and output instructions are decoded, including opcode, destination register and target `0x8a56`. C.JAL has implicit `rd=1`; JAL uses `rd=1` except the tail jump at `0x13eac`, which has `rd=0`.

| Caller section address | Relocation offset | Instruction | Linked full section bytes |
|---|---:|---|---|
| `0x8358` | `0x10` | C.JAL | `83c6240003552400500089069305000cfd25` |
| `0x13b2c` | `0x4` | JAL rd=1 | `9305000bef407ff2` |
| `0x13b78` | `0x8` | JAL rd=1 | `a2464a852286ce85ef407fed` |
| `0x13c2a` | `0x4` | JAL rd=1 | `9305100def409fe2` |
| `0x13598` | `0x10` | JAL rd=1 | `de9403d524009306c00450089305000aef50efca` |
| `0x9bd6` | `0xa` | JAL rd=1 | `4e852286d28593062040efe07fe7` |
| `0x13ea4` | `0x8` | JAL rd=0 | `ba863e86c68542856f40bfba` |
| `0x840c` | `0x10` | C.JAL | `5a9903552900930624000a869305000c2d2d` |

The target symbol is section-backed by the 280-byte TX section at `0x8a56`, whose complete bytes match the BIN. RAM is a section-backed 2,124-byte NOBITS object at `0x2000b18c`; its symbol and compiled provider are checked. TX aliases and unresolved RAM relocations are checked before linking.

## Controls and reproduction

For each aggregate, real strict linker invocations reject missing TX and missing RAM with the expected undefined-symbol diagnostics. A link with the TX section moved to `0x8a58` and a second link with exactly one caller relocation addend changed from 0 to +2 both produce the expected changed destination and are rejected by the same positive validator specifically on that destination. Both mutation controls exercise the first C.JAL caller; they do not separately mutation-test the other seven edges. The positive validator independently checks all eight. C.JAL decoder boundary/invalid-input checks are also run.

From the repository root, with Python and the NDK tools configured as in the existing diagnostics:

```powershell
python -B experiments/v4160-tx-real-callers-next/placed_all.py
python -OB experiments/v4160-tx-real-callers-next/placed_all.py
```

Both commands returned `passed: true` for all four aggregates. Temporary objects, scripts and links are created outside the repository and removed; the original BIN, saved inputs, existing files, formal source and staged work are not modified.

## Independent review and limitations

An independent read-only review confirmed the static checks and identified the first-caller-only mutation coverage above, the need to run both Python modes, and the need for separate documentation. Both modes were subsequently run successfully; this report documents the separate experiment. The review did not itself execute the diagnostic.

This is **saved aggregate extraction with a synthetic layout**, not substitution into a complete aggregate or a fresh aggregate build. Other sections and dependencies are not represented. It is not a full firmware image, runtime or real-device test, integration proof, or flashability claim. The positive links rely on the existing compiler profile, parsers and pinned survey as well as the BIN identity check.
