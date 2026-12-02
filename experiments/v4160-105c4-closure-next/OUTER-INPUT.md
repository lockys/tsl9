# 0x153ee outer input — bounded offline continuation

Image: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. As in the earlier boundary report, assume RV32 little-endian with C and BIN offset zero at PC 0x8000. The hash does not prove the mapping or provenance.

## Evidence and scope

At assumed entry 0x14d2e, the frame saves old s0 and ra, and **0x14d34 `mv s0,a0` is the last explicit s0 assignment before its use at 0x153ee on this selected local path**. The direct call at 0x14d36 enters 0x829e; its decoded body uses a0 only, reads byte 0x2000bfb5, and returns. Subject to successful accesses and no asynchronous changes, it does not clobber s0. Mode byte 3 passes the unsigned <=6 check, indexes the relative table at 0x1a6b8, and its entry at 0x1a6c4 points to 0x153da. There `lhu a5,0(s0)` reads the shared input; the 169 equality edge to 0x15416 is not taken, and the 540 inequality edge at 0x153ea to 0x14da2 is not taken. Thus the **fallthrough** is 0x153ee, where a0 receives s0 before s0/ra/sp restoration and the tail jump to 0x10944. All other table, branch, and indirect edges are outside this model and fail closed.

This is a conditional path from an assumed entry, not proof that entry or mode 3 occurs in a running device. A fragment started at 0x153da assumes its incoming s0 and frame; the 0x14d34 origin is only established for the selected path from 0x14d2e. External calls or other entry histories can change s0 or memory; the selected getter is locally decoded, but no general callee-preservation or complete ABI is established. The downstream 0x10944 / 0x1083c / 0x105c4 observations and their external-call limitations remain those in `../v4160-105c4-caller-boundary-next/README.md`; this experiment stops at 0x10944. Input/frame aliasing matters: the prologue stores into the same finite shared RAM subsequently read by `lhu`. The saved s0 is restored after that use. Unmapped or misaligned accesses fail closed; asynchronous modification and faults are not modeled.

## Reproduction

`outer_input_probe.py` independently decodes the selected RV32/RVC instruction fields and executes a bounded register-controlled path over a single byte-addressed RAM map. Synthetic RAM mappings must not overlap the BIN ROM range, and RAM data accesses overlapping that range are rejected; the only permitted ROM data read is the validated selected table entry. Each fetched instruction must match its fixed original encoding, and that entry must resolve to 0x153da; unsupported instructions/PCs/edges raise exceptions. `image()` checks the fixed size/hash before use; `run()` accepts bytes for mutation testing and therefore callers must invoke `image()` for normal use. Tests mutate original branch register/immediate/opcode, source assignment, call and table bytes in memory and call the same `run()` validation, with no repinning of the instruction guard. Tests also cover alternate branches, fragment assumptions, aliasing and missing RAM. This is a bounded model, not an exhaustive decoder or reachability proof.

```
python -B experiments/v4160-105c4-closure-next/test_outer_input.py
python -B -O experiments/v4160-105c4-closure-next/test_outer_input.py
```

Both runs: six tests passed. No device connection or target execution. `src/native/receive/feature_dispatch_outer.c` was inspected as corroboration, not treated as independent binary evidence. A fresh C/C++ in-place ELF comparison was not performed: its segmented placement/relocation harness would add scope and still not establish caller reachability or ABI. No new source or BIN modification is needed for this finding.
