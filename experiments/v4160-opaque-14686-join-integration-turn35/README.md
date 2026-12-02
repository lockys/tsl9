# 0x14686 candidate and 0x14696 join: integration boundary

This is a read-only analysis of `src/native/receive/ota_dispatch_1467a.inc`, its adjacent source sections `ota_dispatch_14636.inc` and `ota_dispatch_146ac.inc`, `experiments/v4160-opaque-14686-branch-candidate-turn34/candidate.c`, and the previously decoded instruction fields in `experiments/v4160-opaque-14696-taken-turn27/README.md`. Addresses below are the coordinate labels of that bounded decode; source instruction text and decoded fields are distinct evidence, not a claim that source was built into any image. No execution, build, link, reachability or equivalence result is asserted.

## Predecessor and distinct inputs

The actual preceding section ends with `jal ra, tsl9_dispatch19_feature_82a8`; continuation at the next section is conditional on that external call returning to the expected continuation with an appropriate frame and stack pointer. Its effects are not established: stack bytes, registers and branch outcome after it are unknown. In particular, do not substitute values stored before the call for values read afterward.

At the start of `ota_dispatch_1467a.inc`, the actual instructions are `lbu a3, 38(sp)`, `c.li a4, 8`, `c.li a5, 1`, and `bne a3, a4, .Ldispatch20+0x1c`. Conditional on successful accesses and this predecessor reaching the branch:

* Byte `[sp+38] != 8`: branch to the join; incoming `a5/x15 = 1`. Bytes `[sp+44..45]` are not read by this path.
* Byte `[sp+38] == 8`: fall through the source instructions `lbu a5, 45(sp)`, `lbu a4, 44(sp)`, `c.slli a5, 8`, `c.or a5, a4`, `andi a5, a5, 1023`. At the join `a5 = ((B45 << 8) | B44) & 0x3ff`, and `a4 = B44`, with unsigned bytes read in the stated order. The turn34 candidate returns these as `x15` and `x14`; it models only this segment, not the branch or join. Its input must reflect memory at this point, including any external-call changes.

For either path, the join's direct live-in registers are `sp/x2` and `a5/x15`, plus memory `[sp+68..71]`; incoming `a3` and `a4` are overwritten before use. A *generic* entry at the join may have any 32-bit `a5`: the value 1 or the masked byte pair follows only from the corresponding predecessor path. The candidate itself reads only `[sp+45]` then `[sp+44]`, writes no memory, and requires ordinary stable memory and 8-bit C bytes. A full predecessor-to-join model additionally reads `[sp+38]`; it must not unconditionally read 44 or 45 on the taken path.

## Shared join and call boundary

Turn27 decodes the following window; these mnemonics also appear in order in the actual section (the source call names a symbol instead of encoding an address):

| PC | decoded instruction | effect |
|---|---|---|
| 14696 | `c.lwsp a4,68(sp)` | read word at `[sp+68..71]` |
| 14698 | `lui a3,0xfffc0` | `a3 = 0xfffc0000` |
| 1469c | `addi a3,a3,255` | `a3 = 0xfffc00ff` |
| 146a0 | `c.and a4,a3` | mask word |
| 146a2 | `c.slli a5,8` | 32-bit left shift |
| 146a4 | `c.or a5,a4` | combine |
| 146a6 | `c.swsp a5,68(sp)` | write word at `[sp+68..71]` |
| 146a8 | `jal ra,0xd4ea` | transfer; sequential link is 0x146ac |

Let `S` be join `sp`, `V` incoming `a5`, and `W` the word read at S+68. On successful uninterrupted execution through the store, with 32-bit register arithmetic, `R = (W & 0xfffc00ff) | ((V << 8) mod 2^32)`. Before the call, `a3 = 0xfffc00ff`, `a4 = W & 0xfffc00ff`, `a5 = R`, and the word at S+68 is R. For the two specified predecessor paths V is at most 1023, so its shifted bits occupy only bits 8..17; this is not true of arbitrary join inputs. The other registers, including sp, are unchanged by the listed join instructions before `jal`; `jal` writes ra. No concrete W, V, R, slot contents, or execution is known.

The call is outside the candidate and the join arithmetic. Its decoded destination is 0xd4ea; actual source writes `jal ra, tsl9_dispatch20_leaf_d4ea`. Callee return, register clobbers, memory effects, and even return to the next section are unknown. In particular, do not carry R, sp, or any register value across it without an independently established contract. `ota_dispatch_146ac.inc` starts with `andi a0, a0, 1023` and subsequently accesses `68(sp)`, but those are post-call source instructions, not evidence of preserved state.

## Conditions for a C integration

* The candidate's `const unsigned char *stack` must designate a live object containing all actually accessed bytes; the join also requires a valid readable and writable four-byte range at S+68..71. An implementation based on a single contiguous object needs sufficient extent, not merely the candidate's 46 bytes. Address calculation must not invoke C pointer overflow or go outside the object; modulo-2^32 address behavior requires a separate checked address model.
* For a byte-based representation, explicitly state little-endian word assembly and disassembly, use 8-bit bytes and `uint32_t`, cast before shifts and preserve modulo-2^32 truncation. Do not assume arbitrary byte storage can be dereferenced as a `uint32_t *`: alignment, effective type and host byte order matter. The word access at S+68 requires word alignment and valid access, or a separately established misaligned-access/fault contract; byte loads need no stronger alignment.
* The arithmetic summary assumes successful accesses to ordinary stable memory, no interfering concurrent or asynchronous mutation, and an appropriate memory map. Volatile/MMIO reads and writes, access width and ordering, atomicity, faults and partial effects require a separate model. Preserve the actual access order and conditional reads. Any aliasing of the candidate's input, returned representation, join storage, or surrounding live state must not introduce extra reads/writes or change values; a copied snapshot is valid only when the stability and sequencing assumptions justify it.

## Section continuity and link failure risk

`tsl9_ota_dispatch_1467a` is a `naked, used` assembly continuation in `.tsl9_ota_dispatch20`, with local label `.Ldispatch20`; the branch targets an offset within that same sequence and its last instruction calls the named leaf. Adjacent source sections end in a call and begin with continuation instructions, respectively; this is not evidence of an ordinary independent C function entry or return. Replacing only the fallthrough instructions with a standalone C function does not by itself preserve the incoming frame, both control-flow edges, live registers, instruction/section layout, branch offset, symbol relocations, or subsequent call and continuation. Changing section size or placement, or removing required symbols, can make a link fail or make a successful link incorrect; no link failure or success has been observed here. Integration requires an explicit state/continuation bridge and applicable placement and relocation checks, not just the turn34 return struct.
