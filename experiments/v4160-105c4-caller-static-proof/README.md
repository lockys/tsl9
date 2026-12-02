# V4.1.60 0x105c4 bounded caller provenance

Offline static evidence only. Run from any directory:

```
python experiments/v4160-105c4-caller-static-proof/probe.py
python -O experiments/v4160-105c4-caller-static-proof/probe.py
python experiments/v4160-105c4-caller-static-proof/test_probe.py
python -O experiments/v4160-105c4-caller-static-proof/test_probe.py
```

The input is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, exactly 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, mapped at 0x8000. `need` is not an assert: failures, including under `-O`, produce exit 1. The tests mutate actual in-memory reference bytes at every guarded byte, test individual decoder PC/immediate/opcode/register guards, and check normal and optimized subprocesses, including a mutated file's exit status. No source tree, prior run artifacts, target execution, hardware, or external disassembler is needed.

## Evidence and independently decoded edges

All listed bytes and intermediary register-move instruction bytes are fixed in `SITES` and checked before conclusions. RV32 little-endian raw fields are decoded in the script, not taken from an external tool:

| PC | bytes | raw field result / bounded interpretation |
|---|---|---|
| 105c4 | `034535007115133515008280` | `lbu a0,3(a0); c.addi a0,-4; sltiu a0,a0,1; c.jr ra`: returns 1 exactly when byte 3 equals 4. |
| 10948 | `aa85` | C.MV rd=x11(a1), rs2=x10(a0), preserving incoming pointer. |
| 1094c | `17050000130585c7` | AUIPC rd=x10, U=0; ADDI rd=rs1=x10, signed I=-0x388. PC + U + I = 105c4, placed in a0. |
| 10956 | `eff07fee` | JAL rd=x1, signed immediate gives 1083c; RA=1095a. |
| 1083e/10840 | `aa87 2e85` | C.MV a5,a0; C.MV a0,a1: callback in a5, original incoming pointer in a0. |
| 10846 | `8297` | C.JALR rs1=a5, rd=ra: target is (a5+0)&~1, callback receives RA=10848. |
| 10bc6 | `970600009386869a` | AUIPC rd=x13, U=0; ADDI rd=rs1=x13, signed I=-0x658. PC + U + I = 1056e, placed in a3 for the earlier call. |
| 10bce | `2a84` | C.MV s0,a0, saving incoming pointer across the earlier call at 10bda. |
| 10bda | `eff0dfbe` | JAL ra to 107c6, RA=10bde. Its callback was constructed at 10bc6, not the leaf pair at 10be4. |
| 10bde | `2287` | C.MV a4,s0; followed by restoring s0 and ra. The pointer remains in a4. |
| 10be4 | `970600009386069e` | AUIPC rd=x13, U=0; ADDI rd=rs1=x13, signed I=-0x620. PC + U + I = 105c4, placed in a3. |
| 10bf6 | `e1b7` | C.J signed immediate resolves to 10bbe. |
| 10bbe | `6ff09fc0` | JAL rd=x0 (tail jump) to 107c6; does not replace restored RA. |
| 107ca/107cc | `2a84 3a85` | C.MV s0,a0; C.MV a0,a4. Thus a0 for the indirect callback is the saved input pointer. |
| 107d6 | `8296` | C.JALR rs1=a3, rd=ra: target is (a3+0)&~1, callback receives RA=107d8. Synthetic odd/even inputs test target and RA exactly. |

The 10be4 path sets a0 to a separate address using `addi a0,gp,0x147`, a1=10, a2=3; a3 is the function pointer, a4 is the original input pointer. At 107c6 the dispatcher preserves its incoming a0 in s0 and moves a4 to callback a0. At 1094c the dispatcher receives the function pointer in a0 and original input pointer in a1. Branches, earlier calls and return paths mean these are **possible** provenance paths, not assertions that every invocation reaches the leaf.

The local pure-C equivalent of the leaf is `return p[3] == 4;` for a pointer to an object with at least four readable bytes, with suitable object lifetime and provenance. Static placement of a register value does **not** establish those C preconditions, the validity of any caller pointer, or the external callee's behavior. The 10bda call must return normally and preserve s0 according to the assumed RV32 calling convention for the subsequent path; that behavior is not proven here. No claim is made about all callers, instruction reachability, indirect targets generally, execution on device, or external-tool certification.

## Scope of the scan

The entire mapped BIN is scanned at every halfword for exactly the adjacent AUIPC/ADDI same-nonzero-register pattern resolving to 105c4 (hits 1094c/a0 and 10be4/a3), and for raw JAL targets (no hit). Every byte offset is also scanned for little-endian 32-bit literal 0x000105c4 (no hit). This is a byte-pattern scan, not instruction-boundary discovery: it can include embedded data and cannot rule out other register combinations, nonadjacent sequences, compressed branches, computed addresses, relocated/runtime memory or other images. Fixed byte guards cover only the explicitly listed local instruction windows. The hash is an identity guard, not an independent authenticity certification.
