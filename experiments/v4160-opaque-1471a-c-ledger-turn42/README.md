# 0x1471a bounded static ledger

`ledger.py` independently decodes pinned V4.1.60 BIN bytes at virtual addresses `[0x1471a,0x1473c)` (BIN base 0x8000), compares every field against fixed records, and checks the exact quoted C asm block. Records use `(pc, little-endian raw hex, op, rd, rs1, rs2, imm, flags)`; absent operands are null. Immediate flags distinguish signed widths, unsigned stack offsets and RV32 shift widths. The JAL's signed 21-bit displacement is -48354, resolving to 0x8a56; its link is 0x1473c. The following C jump is checked as source only, outside the binary interval.

Live inputs: entry a0, s1, sp and the **old 32-bit word at sp+72**. Before the call, the new word is `(old & 0x3fff) | ((a0 << 14) & 0xffffffff)` and the byte at sp+76 is `(a0 >> 18) & 0xff`. The call receives a0=s1, a1=208, a2=sp+48, a3=29; a4 is `(entry a0 << 14) & 0xffffffff`, a5 is the stored word, ra is 0x1473c. Memory accessed by the callee and post-call effects are not claimed. No target execution or compilation is performed.

Run using indexed Python (with `-B` to avoid cache writes):

```
python -B experiments/v4160-opaque-1471a-c-ledger-turn42/ledger.py
python -B experiments/v4160-opaque-1471a-c-ledger-turn42/test_ledger.py
python -B -O experiments/v4160-opaque-1471a-c-ledger-turn42/test_ledger.py
```

With no arguments, both inputs are read and pinned before and after, even on validation or pin failures. The CLI always reports global `passed: false` and `ok: false` and exits 1; `bounded_passed` alone reports whether the local ledger checks succeeded. Unsupported arguments are rejected without echoing their contents or reading inputs. On any input or argument failure, records, inputs, outputs and JAL target are null rather than observations. The Python `run()` API retains `ok` as a bounded result, while its global `passed` remains false. Tests mutate every instruction bit, each C string line's quote, a source operand, signed boundaries and malformed encodings, and exercise default, unsupported-argument and failed-input CLI behavior. This is a bounded static statement, not a behavioral or hardware proof.
