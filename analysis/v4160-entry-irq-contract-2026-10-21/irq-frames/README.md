# Original entry / IRQ software-frame contract

The original ID2966 bytes show several different entry/return contracts. They do not establish a common C ISR ABI or a hardware interrupt frame. The audit checks the current **681 allocations / 8,280 RELA / 1 named UND** C/C++ objects and numeric witnesses against the original 76,800-byte source, SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. No native source or ROOT/D file is changed.

`frame-map.json` is the exact two-frame interface for a bounded memory/frame model. `report.json` adds fresh source-bound r2 rows, raw-decoded stack operands, complete finite local CFGs, SP arithmetic at each terminal, calls/link PCs, CSR fields and original span hashes. Those facts are suitable for a conditional host memory/register contract; they are not a CPU stepper or hardware ISR implementation.

## 8448 inherited frame and 8498 locally saved frame

Both use this word-slot order; the 29 GPRs occupy offsets 4..116 in steps of four:

`ra,tp,t0,t1,t2,s0,s1,a0,a1,a2,a3,a4,a5,a6,a7,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11,t3,t4,t5,t6`.

There is no `gp` slot. `sp` changes arithmetically rather than being loaded from a saved register slot.

| Entry | Actual operations | Missing condition |
|---|---|---|
| `8448..8496` (78B) | `8448` makes mask32; `844C` CSRRS sets bits of CSR804. `8450` loads MEPC value from word0 of incoming SP, `8452` writes MEPC. `8456..848E` reloads the 29 GPRs. `8490` adds128 to SP, `8492` MRET. | No local frame allocation/producer. The incoming frame, its MEPC/GPR contents, GP, stack ownership/alignment and physical CSR804 effects are external conditions. Net software SP change is +128. |
| `8498..851E` (134B) | `8498` subtracts128 from SP; `849A..84D2` saves the same 29 GPRs. `84D4` sets a1=GP+384, `84D8` loads a0 from that slot; `84DA` JALR a0 links RA=`84DE`. Live reloads `84DE..8516`, SP+128 at `8518`, MRET at `851A`. | No NULL/validity branch before the call. Callback normal return and SP/GP/CSR behavior are not proved by the pointer. MEPC/mstatus are neither saved nor restored locally. |

At `84DA`, a0 contains the callback target and a1 the slot address (`20004180` if the reset GP value is used). Other GPR values retain entry values except the explicit SP/RA changes; no C argument signature follows. Word slots 0,120,124 are not explicitly accessed by this body. Every post-callback restore is a **live** stack read: modifications of saved words by an aliased callback must not be replaced with cached entry values in a memory-contract model. A callback changing SP/GP/MEPC is an unresolved external contract, not something the stores automatically repair.

## Other finite captured entry bodies

| Body / source extent | Software saves and terminals |
|---|---|
| `979E..9958`, 442B | Own16B frame saves/restores only s0@12, s1@8, s2@4. MRET `9802`, netSP0. RA and locally changed a0/a3/a4/a5 are not saved by this prologue; direct/indirect callees may affect more registers. **338 reachable bytes lie after the first MRET** and branch back to the common epilogue. |
| `12C24..12C58`, 52B | Status-zero branch reaches MRET `12C54` without frame. Nonzero path allocates32B at `12C32`, passes SP+12 to ordinary callee18D78 at `12C38`, reads local byte22 / halfword12, passes SP+23 to12BC8 at `12C4A`, restoresSP at `12C4E`, MRET `12C50`. No GPR/RA saves. Both terminal SP deltas are0 under normal-return/SP-preserving callee conditions. Buffer/callee safety is a separate contract. |
| `16FB6..17002`, 76B | No stack/GPR save. Changes a4/a5 and GP+360 flag bits; MRET `16FFE`. |
| `19BD4..19BF0`, 28B | No stack/GPR save. Writes GP+392, directly calls18E86 at `19BDE`,19296 at `19BE4`,19272 at `19BE8`, MRET `19BEC`. The calls alter RA. |
| `1873E..1874A`, 12B | No stack/GPR save. Loads a5 from RAM`20000004`; C.JALR `18744` links RA=`18746`; MRET `18746` follows a normal callback return. No NULL guard. The entry a5/RA and callback effects require external preservation if relevant to an interrupted context. |
| `18734`, `18738`, each4B | Standalone encoded MRET, no software saves. `18738` appears as captured word2. `18734` is adjacent to reset but is not its fallthrough. |
| `1873C`, 2B | C.J to itself, no return. |

Seven one-hop direct callees are audited separately:81B0,93EE,12BC8,18D78,18E86,19272,19296. **18D78 is not a captured vector target.** Its ordinary164B body has RET `18E06` and RET `18E1A`; 20 reachable bytes follow the first RET. Likewise12BC8 has eight reachable bytes after RET `12C1A`.19296 is a no-link tail jump to19282, not a RET leaf. The report does not replace their ordinary return behavior with MRET or claim their recursive/resident callees preserve interrupt state.

## Captured vector and reset

The captured pointer view is `[8038,8180)`, 328B /82 words, SHA `dcf1fce6dc582b6090bdb1f7d5e27376eddab378f2e2f58a44ac4c54bf120ce2`. Nondefault body references occur at captured indices5/8→8448,36→12C24,39→16FB6,45→979E,57→19BD4,63→1873E,64→8498. These are **captured word indices**, not asserted physical IRQ identities. The view length and zero words do not prove the hardware table extent. All57 distinct2B loops at `[18638,186AA)` are checked independently of which ones appear in the view.

Reset's original138B `[186AA,18734)` sets numeric GP=`20004000`, SP=`20010000`, copies128 initialized bytes from1AB60 and zeroes through BSS end`2000C958`. Its later CSR operations are:

| PC | Actual operation / source value |
|---|---|
| `186FA` | CSRRW CSR`BC0` with31 |
| `18700` | CSRRW CSR`804` with3 |
| `1870C` | **CSRRS MSTATUS with mask`1888`**, retaining prior bits; not an overwrite |
| `1871C` | CSRRW MTVEC with`8038 OR3 =803B` |
| `18720` | JAL clock helper1874A |
| `1872C` | CSRRW MEPC with9008 |
| `18730` | JAL x0 to40000; no source fallthrough into18734 |

The audit lists current admitted direct targets to18734 separately. None of the CSR numerical values proves MCU identity, actual vendor mode3 behavior, automatic hardware GPR/CSR saves, stack switching, nesting or interrupt acceptance. The initial MSTATUS value, resident40000 behavior and physical memory capacity remain unknown. Source preservation and a numerical CSR operation do not establish physical IRQ compatibility.

Twelve raw operand counterfixtures reject wrong frame delta/slot/register, callback loss of link, wrong MEPC slot/CSR operation, CSR804 overwrite, RAM4 loss of link, MSTATUS overwrite, MTVEC mode alteration, MRET→RET and reset JAL-link alteration. Complete local CFG walks retain cold blocks instead of stopping at the first RET/MRET. No original or rebuilt target instruction is executed or emulated.

Read-only replay from the workspace root:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-entry-irq-contract-2026-10-21/irq-frames/check-irq.py --check
```

The checker uses only the pinned local artifacts and existing r2. After sealing this scope stops writing. It makes no hardware, native-BIN, OTA or full IRQ-ABI claim.
