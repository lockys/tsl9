# Four original callback frontier contracts

**No canonical closure or new native stage is recommended for these four reviewed entries.** The smallest, most deterministic candidate is the 30-byte adapter at `1979A`; its original instructions and separate conditional storage are complete. The missing piece is the original resident's actual consumption of its stored callback field, including arguments, return handling and IRQ/task context. Allocating the already-captured bytes again, giving their address an alias, or changing a canonical symbol's type would not supply that evidence.

This bounded review focuses on `1979A/197BE/197F0/1995C`, not an exhaustive re-audit of the other six callback-class obligations. It pins current original ID2966 and the existing 640-allocation/8107-RELA stage. C11 and C++17 actual ET_REL objects and original-VA witnesses were read, not rebuilt; all 31 true UND symbols remain intact. No native/provider/ROOT/D mutation, target execution, emulator or network operation is performed.

## Complete current references to the four entries

| Canonical target | Actual HI / own LOW | Materialized register | Original consumer |
|---|---|---|---|
| 1979A | 19A76 / 19A7A | a4 | 19A7E stores SP+72 = record+56 |
| 197BE | 19A80 / 19A84 | a4 | 19A88 stores SP+76 = record+60 |
| 197F0 | 19A92 / 19A96 | a5 | 19A9E stores SP+60 = record+44 |
| 1995C | 19B26 / 19B2A | a0 | 19B2E passes it to pointer loaded from 40080 |

Each canonical is still GLOBAL NOTYPE, size/value zero, SHN_UNDEF in both actual objects. Each entry also has a separate real NOTYPE size-zero conditional-storage label. These are distinct identities. The checker verifies each actual HI23/own-LOW24 pair, source register, original target arithmetic, exact stack-store offset, actual section/offset and all captured bytes against the original source and numeric witness.

An independent field scan of **24025 current allocated-code instruction boundaries** found no direct jump, branch or call to these four entry addresses. Its only actual-code adjacent AUIPC/ADDI materializations are the four pairs above. The full captured 76800-byte image contains no exact four-byte literal of these addresses at any byte alignment. These bounded negatives do not exclude arbitrary RAM aliasing, resident writers, unobserved indirect control or bytes elsewhere in physical flash.

## Smallest candidate: 1979A

`[1979A,197B8)` is 30 bytes, with no local branch or gap:

- `1979A/1979E` load the indirect callee from numeric slot `4004C`.
- `197A0` creates a 16-byte frame. `197A4` saves RA at frame+12.
- `197A2` preserves input `a2` in `a4`; `197A6` shifts input `a1` left by two in uint32 arithmetic; `197AA` moves input `a0` into `a1`; `197AC` moves the saved input `a2` into `a0`.
- `197AE` calls the loaded pointer. Its outgoing register relation is therefore `a0=input_a2`, `a1=input_a0`, `a2=uint32(input_a1 << 2)`.
- If the callee returns with the expected stack and saved RA intact, `197B0` restores RA, `197B2` sets result `a0=0`, `197B4` restores SP and `197B6` returns. The zero is unconditional on that normal-return path; it does not establish successful memory access.

No local check bounds the input word count, multiplication wrap, source extent or destination extent. Registers a0/a1/a2/a4/a5 and RA/SP have the observable roles described above; no C function type or original resident calling convention is invented.

**Shortest missing edge:** in the original resident, identify the instruction which reads the record's field+56 and invokes that value. Establish its actual input a0/a1/a2, count/buffer domain, return consumption, stack/register convention and IRQ/task context. Also establish the original slot4004C implementation's required contract. A public candidate's memcpy declaration or equal numerical slot address cannot replace this original-resident evidence.

## The record escapes into resident code

In `199E2`, the record base passed to resident is `SP+16` in the 96-byte frame. After storing the three fields above, `19AE2/19AE6` load a pointer from `400A4`, `19AEA` sets a0 to SP+16 and `19AEC` JALRs that pointer. `19AEE` requires returned a0 to be zero; otherwise `19AF0` loops. The original captured image contains no implementation for this resident consumer. It does not reveal whether the record is copied, which fields are retained, or when/context in which they are invoked. The stack record's lifetime after return is likewise not established.

The nearby direct helper is explicitly **not** a callback-record consumer: `19AAC` sets a0 to **SP+8**, then `19AB4` calls `18F56`. That helper writes only a0+0..5 from the fixed read addresses in its own instructions. The following local loop copies these six bytes to SP+40..45. It never supplies evidence for a load or invocation of record+44/+56/+60. Descriptions that merely say the record is “near” this helper must not be used as a dispatch chain.

## Why the other three do not provide a shorter closure

- `197BE` has a real original flash-operation chain: `18E98`, `18EC4`, `18EF2`, `18EB6`, then `19764`. It saves incoming a0/address in s0 and a2/buffer at frame+12; incoming a1/count is not used by the wrapper. Existing source analysis identifies the programming helper as a fixed 64-word/256-byte operation. That still does not establish that the original resident always supplies the required count/buffer domain, has flash ownership, or invokes it outside conflicting IRQ contexts. Returned zero is not a hardware-success proof.
- `197F0` preserves concrete peripheral save/configure/poll/restore instructions in 364 bytes. It is stored at record+44. The archived V1.40 header places `tsCB` at that candidate layout point; this is not a read/write or random-seed field classification proved from the original resident. The original field consumer and physical peripheral/IRQ contract remain missing.
- `1995C` is a 134-byte event-bit/resident interaction body, passed through slot40080 at `19B2E`. The registrar's returned low byte is stored at `19B34` via GP+388 (`20004184` under the already-captured reset's GP contract). The original resident event callback invocation site and its input registers remain unavailable. Local timer-dispatch code at `901A` must not be substituted: no original value chain connects this registration to that distinct local dispatcher in this evidence.

The saved candidate header's readFlashCB/writeFlashCB/tsCB names and prototypes explain useful profile hypotheses. They do not prove installed-resident identity, original callback ABI, input domains, lifetime, or physical dispatch. A conditional captured body and a canonical source contract remain separate facts.

## Recompute and seal

```powershell
python apk-analysis/tsl9-v4160-literal-contract-2026-10-21/callback-frontier/inspect-callbacks.py --check
```

This performs read-only r2 disassembly and host raw-field/ELF parsing, rederives `review.json`, and verifies the local seal. It neither runs the original/rebuilt RV32 code nor recompiles the whole baseline. The review is complete for the four stated roots and stops at the explicitly identified resident edges; no “zero evidence means impossible” or global ABI claim is made.
