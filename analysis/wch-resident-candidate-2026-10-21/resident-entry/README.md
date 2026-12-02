# Candidate resident entry and comparator

This is static analysis of an official, archived **V1.40 SDK candidate**. It does not identify the installed TSL9 resident, provide its ABI, generate a provider, or execute/emulate candidate instructions. The independent checker parses raw operands and CFGs, verifies the sealed sparse Intel HEX carriers, and uses existing read-only r2 disassembly.

The original TSL9 reset's `MEPC=0x9008; JAL x0,0x40000` has a plausible conditional counterpart here: candidate `40000 -> 6E06E` initializes resident RAM and eventually reaches MRET at `6E0AE`. This is an entry-shape relationship, not proof that this candidate can run on the original device.

## Header and selected slots

`40000` is the four-byte direct jump, `40004` is zero, and `40008..40034` contains 22 captured 16-bit UUID constants. The version string is instead reached through table word `40034 -> 6E890`: `CH32V20x_BLE_LIB_V1.40`. No complete function-table extent is inferred.

| Slot address | Stored value | Candidate header role | Source coverage |
|---|---:|---|---|
| 40034 | 6E890 | VER_LIB string | Actual flash capture |
| 4003C | 20000442 | Boolean tmos_memcmp | Copied from flash 406F2 |
| 40048 | 2000039C | tmos_memset | Copied from flash 4064C |
| 4004C | 20000332 | tmos_memcpy | Copied from flash 405E2 |
| 40130 | 4CFBA | GATT_RegisterService | Actual flash capture |
| 40174 | 6DA20 | GAPRole_SetParameter | Actual flash capture |
| 401A4 | 6D6F2 | GAPRole_PeripheralStartDevice | Actual flash capture |

The low-RAM values are not malformed pointers or evidence of absent code. Their load-image mapping is explicitly established by this candidate's initialization operands. API labels are the candidate header declarations; only the comparator body is semantically examined here.

## Entry and copy/zero boundaries

The startup `[6E06E,6E0B2)` is 68 bytes/18 instructions. It resets GP to `20004000` and SP to `20010000`, copies twelve words `[402C0,402F0)` to `[20000010,20000040)`, calls `6DFFC`, then executes MRET. The copy is bounded by its actual unsigned branch fields. The candidate entry does not write MEPC.

Initializer `[6DFFC,6E06E)` is 114 bytes/32 instructions. It stores `200007D0`, `20002568`, and `20002E80` into RAM words `20000000`, `+4`, and `+8`. These correspond to candidate RAM jump-table entries, without proving an original-device callback ABI. Word `2000000C` is not initialized by this bounded entry path.

The copied 48-byte helper view contains a copy fragment `[20000010,20000022)` and zero fragment `[20000022,20000040)`. Neither helper is executed by this analysis. Their raw unsigned comparisons matter:

- Copy `20000010` contains `BGEU a2,a1` (`6373B600`), so `a2` is an **inclusive final word address**. It copies while destination `a1 <= a2`, then returns. It is not an end-exclusive memcpy convention.
- At `6E03E`, source `402F0` is copied to destination `[20000040,20002EC0)`: 11904 bytes, 2976 words, last word starting `20002EBC`. All source bytes `[402F0,43170)` are captured.
- At `6E05E`, source `6EC94` is requested for destination `[20002EBC,20002F4C)`: 144 bytes, 36 words. The second copy overwrites the previous copy's last four destination bytes. Only 140 source bytes are captured; the final requested word `[6ED20,6ED24)` is absent from the sparse HEX. This analysis does not synthesize that word.
- The tail at `6E06A` resolves to the copied zero helper `20000022`. Its comparison is also inclusive: it zeros `[20002F48,20003668)`, 1824 bytes/456 words, with the final word starting `20003664`. If all earlier transactions complete, this overwrites the second copy's last, source-unknown destination word. That later overwrite does **not** prove that the preceding missing-source read is nonfaulting or physically mapped.

The original HEX has 191744 captured bytes within `[40000,6ED20)`, with 32 bytes of interior holes preserved by the carrier decoder. The extra four-byte read above is outside even that bounding range. Successful memory accesses, executable low RAM, instruction visibility/coherence after copying, a valid numeric stack, MSTATUS/MEPC/vendor MRET semantics and safe interrupt interleaving remain conditions. No reserved-RAM ownership, physical capacity or initialization atomicity is claimed.

## Comparator: complete static CFG under an explicit Xwchc profile

The mapped comparator is `[20000442,2000048A)`, **72 bytes/23 instructions**, loaded from `[406F2,4073A)`. Its complete bounded local CFG includes both returns, no calls and no filled holes.

1. `442` loads MMIO base `40024000`; `446` reads the word at `4002420C` into `a4`; `44A` writes zero there; `44E` executes FENCE.I. These transactions occur before null/length checks. The physical register's purpose is unknown here.
2. `452` branches on `a0==0` to `45A`; `454` does the same for `a1==0`. `456` sets index `a5=0`; `458` enters the loop only if `a2!=0`. Thus either null input, or zero length, reaches the result-one path without input-buffer reads.
3. `46C` computes `a6=a0+a5`; `470` computes `a3=a1+a5`. `474` performs a standard LBU from the first input, then `478` reads the second input under the vendor profile described below. Input read order is first buffer, then second buffer, for each index.
4. `47A` compares the two zero-extended bytes. Equality goes to `466` (increment index), then `468` exits if index equals length, otherwise loops to `46C`. First inequality reaches `47E`.
5. Result-one path: `45A` reloads MMIO base, `45E` writes saved `a4`, `462` sets `a0=1`, `464` returns. Result-zero path: `47E` reloads base, `482` writes saved `a4`, `486` sets `a0=0`, `488` returns. There is no post-restore FENCE.I in this body.

For nonnull inputs and positive length, and assuming the Xwchc semantics and successful reads, indices are `0..length-1`, stopping at the first mismatch. Pointer addition is unsigned 32-bit arithmetic; there is no subsequent wrap/null guard. This is Boolean equality, not the signed lexicographic result of standard C `memcmp`. The null behavior is part of these bytes, not an imposed API expectation.

### Instruction-profile evidence

At `20000478`, raw bytes `94 22` (`0x2294`) are rendered by the installed standard r2 decoder as `fld fa3,0(a3)`. That original rendering remains in `contract.json`. It must not silently be treated as a standard RV32IMAC byte load.

Saved primary LLVM source `RISCVInstrInfoXwch.td` instead defines `QK_C_LBU` under **HasVendorXwchc**, funct3 `001`, quadrant zero, with a `CompressPat` for standard LBU. Its immediate mapping is bit12 to offset0, bits11:10 to offset4:3, and bits6:5 to offset2:1. The checker independently decodes `0x2294` as GPR `rd=a3`, `rs1=a3`, offset zero, width one, zero extension. It cross-checks six official LLVM encoding vectors for offsets 0/1/2/4/8/16 without installing or running a new toolchain.

This supplies a primary-source **conditional Xwchc interpretation** and completes the candidate comparator semantics under that profile. It does not prove the physical original MCU's ISA profile, installed resident bytes, CPU behavior or TSL9 equivalence.

## Historical mapped-callee comparison

The separately saved December-2023 candidate has marker `V1.31`, entry `40000 -> 6DE7E`, and initializer call `6DEBA -> 6DE0C`. Its own raw operands establish seed source `40280`, first copy source **402B0**, destination `20000040`, and copy-helper call target `20000010`. Consequently its RAM comparator at `20000442` comes from flash **406B2**, not main V1.40's 406F2.

Only after deriving that mapping does the checker compare the 72 bytes: they are exactly equal. The main and historical comparator therefore share this bounded candidate behavior under Xwchc. Comparing both files at the same flash address would not establish the mapped function's equivalence. The historical marker's first 21 bytes match the runtime's embedded `...V1.3` prefix; the complete NUL-terminated strings do not match, and neither prefix equality nor this one callee proves original resident identity.

## Recompute and limits

```powershell
python apk-analysis/tsl9-wch-resident-candidate-2026-10-21/resident-entry/inspect-entry.py --check
```

The checker rederives `contract.json` and `source-map.json`, validates the upstream carrier seal and all local seal members, and leaves files unchanged. It checks raw unsigned branch/register/immediate fields and rejects five in-memory raw-operand mutations (exclusive copy/zero comparisons, MRET replacement, changed last-word operand, inverted result literal). Those mutations are parsed host byte dictionaries, not target executions or executable test fixtures.

No generic engine, native project, ROOT/D source or previous sealed scope is changed. No provider, repaired image, hole-filled BIN, hardware result or OTA-readiness claim is produced.
