# Raw incoming jump patterns to 0x14098

**Historical receipt warning:** `results.json` is stale, local-only historical evidence. Its `passed: true` is globally invalid; do not rely on it as a passing result. It is retained unchanged as a receipt.

Reference: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, 76800 bytes. This scan assumes the raw image maps at 0x8000; file offset 0 corresponds to that address. It examines every complete halfword start, including overlapping 32-bit windows, using little-endian RV32 JAL and RV32 C.J/C.JAL encodings. Displacements are sign-extended and addresses wrap modulo 2^32. Truncated 32-bit windows cannot match.

The historical `results.json` records 23 raw matches, their inclusive file byte ranges, addresses, raw bytes, operations, and signed displacements. The known pattern at 0x1473c is `b1ba` C.J, displacement -1700, target 0x14098. This is a raw pattern inventory: it does not distinguish code from data, establish instruction boundaries or execution, or cover indirect transfers or other encodings.

Run using indexed Python: `python -B scan.py` and `python -B -m unittest -v`, then `python -OB -m unittest -v`. All CLI invocations, including the default and unknown arguments, produce JSON `passed: false` and exit 1; `bounded_passed` separately reports whether the scoped inventory succeeded. The input is hashed before and after even on errors. Tests mutate the actual immediate bit 3 of a copy of the known encoding (`b1ba` to `b9ba`), changing its target to 0x1409a; the reference itself is never modified.
