# Bounded 0x81ee producer path (fallback)

No non-duplicate complete leaf was established in this bounded turn. Therefore no C lift or codegen equivalence is claimed. Instead this checks a previously unresolved incoming value at writer A8BC. This is static evidence, not execution, and is not a complete predecessor, caller or writer inventory.

Inputs: explicitly requested GitHub-main commit `d6e2391030eee86cc73426c206c47c7750e00c57` (local `main` instead resolves to `0dcc6986b7510080d0b18a1a9e1d6d8a1f9c0681`, so it was not used). Git object `src/native/receive/record_field_transitions.c`, blob `2e974f2e4fd6ad6c7c60aee940a92828dc1d7fa3`: lines 339–358 set a5=1 and branch to A84C; lines 483–489 branch to A8A6; lines 608–633 show the subsequent comparison and store. Read with `git show d6e2391030eee86cc73426c206c47c7750e00c57:src/native/receive/record_field_transitions.c`; these are source-level evidence, not firmware bytes. Reference firmware: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, linearly mapped at 0x8000.

Prior local evidence `experiments/v4160-81ee-byte-provenance-turn78/README.md` found A8BC's byte target but left its incoming a5 unknown. `experiments/v4160-81ee-three-callers-turn77/README.md` separately identifies three bounded direct call sites for the 81EE reader. Neither previous result is newly proven by this experiment.

The checked specific path is A7E2 (c.li a5,1), A7E4/A7E8 (mask a3/a4), A7EC (beq a2,a5 not taken), A7F0 (c.beqz a2 taken to A84C), A84C (bgeu a5,a3 taken to A8A6), A8A6 (bgeu a5,a4 not taken), A8AA/A8AE (load a4 from 0x2000BED5), A8B2 (beq a4,a5 not taken), A8B6/A8B8/A8BC (set a0, form address, store a5). Under those exact edges, successful memory operations and no asynchronous register/memory interference, a5 remains 1 and A8BC stores byte 1 at 0x2000BED5. The path requires a2=0, masked a3<=1, masked a4>1, and loaded byte !=1. These are conditional register and memory facts, not a claim that inputs can occur, that this is the only entry, or that the byte remains 1 until a read. The unsigned load at A8AE is a prior read, and the branch prevents the selected store if that load returned 1; memory races and physical aliases remain unknown.

`proof.py` pins all bytes in three selected windows and decodes branch operand fields and displacements, compressed branch fields, and AUIPC/SB fields and address. Other instruction interpretations and dataflow are manual and rely on exact pinned bytes; the program does not simulate instructions. `test_proof.py` flips each bit of every byte in those windows with identity checking disabled and requires rejection, tests hash rejection outside windows and wrong-opcode handling. This is mutation detection, not semantic equivalence. No existing scripts are imported. Run from repository root:

```
python -I -B experiments/v4160-main-leaf-lift-turn/test_proof.py
python -I -OB experiments/v4160-main-leaf-lift-turn/test_proof.py
```

No compiler, host C, ISA simulator, target, hardware, installation, checkout, or worktree is used.
