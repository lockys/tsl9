# 145e2 call and two post-return instructions — bounded static record

`survey.py` reads only the pinned 76800-byte V4.1.60 BIN, with address-to-file mapping `pc - 0x8000`. It checks the entire SHA-256 and the physical slice `[145e2,145ea)` both before and after. Expected bytes `ef307fcc22579256` are independently recorded in the pre-existing local evidence `experiments/v4160-145e2-callee-contract/survey.py` (`WINDOWS`, end of the 145a0 window); this is an existing evidence record, not an independently captured disassembly log. No such log was established here, so this does **not** claim the requested independent-log provenance. The earlier annotated source at `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` labels the continuation and its halfword boundaries; those annotations are a guide, not decoding proof.

Bit extraction from the actual bytes checks instruction-specific opcode, register and immediate fields:

| PC | bytes | decoded |
|---|---|---|
| 145e2 | ef 30 7f cc | JAL x1, 82a8; displacement -c33a, link 145e6 |
| 145e6 | 22 57 | C.LWSP x14, 40(sp) |
| 145e8 | 92 56 | C.LWSP x13, 36(sp) |

Only these two continuation instructions are in scope. The symbolic record uses memory and sp **after** the unknown callee, not the pre-call frame. Return to 145e6, preservation of the caller's sp, aligned readable ordinary memory and absence of fault/interference are assumptions where needed, not observations. The callee may not return and its memory effects and return values are unknown. Other entries, subsequent control flow and complete function semantics are not established. No C executable, target execution, ISA emulation or hardware is involved.

Run with indexed Python, from the repository root:

```
python -B experiments/v4160-opaque-145e6-next-turn22/test_survey.py
python -O -B experiments/v4160-opaque-145e6-next-turn22/test_survey.py
python -B experiments/v4160-opaque-145e6-next-turn22/survey.py
python -O -B experiments/v4160-opaque-145e6-next-turn22/survey.py
```

The survey checks nine in-memory opcode/register/displacement mutations, requiring their exact field-specific errors. `bounded_checks_passed` reports this limited survey; global `passed` remains false and the survey exits 1 even on success. Tests expect this in both interpreter modes. No old files or BIN are modified.
