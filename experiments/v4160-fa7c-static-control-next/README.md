# 0xfa7c static control

This standalone control checks every instruction in the guest-address interval **[0xfa7c, 0xfae6)** (33 rows, 106 bytes). It reads the original `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, checks length 76800 and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, and uses the repository's linear mapping `file offset = guest PC - 0x8000`. The hash pins identity, not provenance or the correctness of the mapping.

The fixed ledger in `control.py` specifies all addresses, exact bytes, widths, mnemonics and operands. Live output is parsed strictly, compared against that ledger, and required to cover exactly the window. RV32 branch/JAL and compressed branch/jump immediates are also decoded from bytes to check their absolute targets. The external tool is the indexed `C:\Users\locky\Tools\radare2\bin\rasm2.exe`, invoked as `-a riscv -b 32 -s 0xfa7c -D <window hex>`; failures, stderr and malformed or unexpected rows fail closed. The tests mutate each actual window byte and each parsed row field, test target changes, identity, malformed rows and tool failures.

This is independent of other experiments' code and expected rows, but **uses the same disassembler family/tool as existing repo controls**. It is not an independent CPU implementation, runtime execution, behavioral proof, or evidence that any C model is equivalent. The target arithmetic is a separate static immediate check, not a full instruction decoder.

From this directory, with Python and the indexed executable available:

```
python -B control.py
python -B -m unittest -v test_control
python -B -O -m unittest -v test_control
```

`-O` is Python optimized mode; the checks do not rely on `assert` statements. No firmware is modified.
