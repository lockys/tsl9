# Original arguments and conditional V1.31 registry behavior

The saved December-2023 reference carrier has `40130 -> 4CF22`. Its actual instructions support a service registry with a separately retained callback-record pointer. This is useful conditional evidence, not identification of the installed resident ROM or closure of any original canonical obligation.

Original ID2966 observations remain separate:

| Original source | Observed arguments and storage |
|---|---|
| `8FB8..8FCC` | Load nominal slot `40130`; `a0=live GP`, `a1=4`, `a2=16`, `a3=19DFC`; indirect call at `8FCC`. Its returned status is not checked before subsequent calls. |
| `19DFC..19E08` | Three observed words `[0,888C,0]`. |
| `887A..8884` | Pass `19DE0` as `a2`, with `a1=0`, to nominal `401A4`. |
| `19DE0..19DEC` | Three observed words `[8B90,0,85C8]`; this is a different registration path. |
| Reset `186AA..18734` | Original initializer `1AB60..1ABE0` supplies 128 bytes to the GP region. Its first64 bytes match four candidate 16-byte attribute layouts. This establishes a reset snapshot; it does not establish unchanged values when registration or later callbacks occur. |

Under the explicitly selected LLVM **Xwchc** encoding profile, reference `4CF22` stores count as a halfword at `SP+8`, key size as a byte at `SP+10`, and attribute pointer as a word at `SP+12`. It passes this descriptor to `4CE22`. The latter checks nonzero count, a key-size range of 7..16, UUID-helper results and handle-space conditions. It writes a halfword handle at offset10 of each attribute, using a16-byte stride. An allocated12-byte service node holds a next pointer and an8-byte descriptor copy; the list head is `20002F88`.

The historical candidate's mapped byte-copy helper at `20000332` comes from flash `405A2`. It copies source bytes to destination in ascending order and surrounds its operation with a saved MMIO-word clear, FENCE.I and normal-return restore. Pointer validity, MMIO success and the initialized RAM mapping remain conditions. This is not an assumed standard-library ABI substituted for the raw helper.

After service registration succeeds, `4CF22` permits a null callback pointer. With a nonnull pointer, it reads the first attribute's handle (`LHU +10`), requires it nonzero and allocates a separate12-byte callback node. It stores a next pointer at+0, the first handle as a halfword at+4 and the **original callback-record pointer** at+8. It appends this node to `20002F94`. It does not copy or immediately read the three callback words.

Reference `4B650` searches those nodes by the halfword first handle and returns their record pointer. Later consumers read separate fields:

| Field | Actual reference consumption |
|---|---|
| record+0, word | `4C44E` loads `a7`; `4C464` calls it. Arguments derive from enclosing entry `a0,a1,a3,a4,a5,a6,a7`. |
| record+4, word | `4BB5C` loads `a6`; `4BB70` calls it with enclosing entry `a0`, the attribute returned by a mapped lookup, and enclosing `a2,a3,a4,a5`. This supports the saved header's write-callback candidate role for original `888C`. |
| record+8, word | `4B676` returns the word; examples `4C492`, `4BD22`, `4BE3A` indirectly call it with locally observed opcode arguments10 or18. |

Missing record/field pointers on the shown read/write paths produce status14. Callback return values are consumed by their enclosing handlers; the bounded source windows do not establish every transitive handler effect or original callback ABI.

Partial effects matter. The service table can already have handles assigned and its node appended before callback-node allocation. Subsequent zero-first-handle or allocation failure returns2 or19 without a local rollback. A callback record must remain readable and stable until the later field load; registration-time contents alone do not establish that lifetime.

Nominal `401A4` instead resolves to reference `6D506`, which conditionally stores its `a2` pointer at `20002FF0`. Bounded later paths read word+0 and word+4 and indirectly transfer to them. The third field's invocation is not established by these windows. This supports separation of original `19DE0` from the service callbacks at `19DFC`; it does not establish the installed resident's field layout.

The optional adjacent observation `401B0 -> 6AD8E` saves nonnull `a2` at `20002FB4` after an optional `a1` helper call. Its complete callback-record read domain is not traced here. Original words `1A668=[10D30,10D2E,0]` and `1A674=[10C36,11544,10C34]` are retained as raw observations only; grouping and complete object extents remain unknown.

`report.json` contains original/reference source hashes, bounded raw instruction maps, standard r2 renderings, conditional Xwchc operands, three verified prior seals and eight raw-operand mutation rejections. Standard r2 treats some vendor instructions as floating-point or invalid and can lose an instruction boundary. The checker preserves raw16/32-bit prefix boundaries and labels that limitation explicitly instead of inventing instructions. These windows are not a complete global CFG or alias scan.

Replay from the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/rom-gatt-contract/check-contract.py --check
```

No new provider, native/ROOT/D change, target execution, emulator, network request, hardware result or OTA claim is produced. The12-byte snapshots may describe candidate conditional reads; they are not evidence of an original complete C object or sufficient reason to resolve the original canonical symbols.
