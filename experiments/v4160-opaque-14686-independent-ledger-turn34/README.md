# Independent static ledger: [0x14686, 0x14696)

The literal window in the pinned V4.1.60 BIN (address base 0x8000) is `8347d1020347c102a207d98f93f7f73f`. The independently decoded, exact record list is in `ledger.py`; the pinned source has the corresponding five contiguous assembly lines. This is a comparison of source text and binary encodings, not proof of a build relationship.

| PC | raw | instruction | operands / memory effect |
|---|---|---|---|
| 14686 | 02d14783 | lbu | x15 ← unsigned byte at x2 + 45, zero-extended to 32 bits |
| 1468a | 02c14703 | lbu | x14 ← unsigned byte at x2 + 44, zero-extended to 32 bits |
| 1468e | 07a2 | c.slli | x15 ← x15 shifted left by 8 |
| 14690 | 8fd9 | c.or | x15 ← x15 OR x14 |
| 14692 | 3ff7f793 | andi | x15 ← x15 AND sign-extended immediate 1023 |

All register operands are 32-bit RV32 integer registers; signedness does not change their width. The only memory operations are the two unsigned 8-bit loads above; there are **no stores** in the window. Their effective addresses are `(x2 + signed immediate) mod 2^32`; x2 and memory contents are unknown. The instruction encodings alone establish neither reachability nor successful access or execution.

`ledger.py` implements only the instruction forms needed here, rejecting unsupported encodings, reserved compressed forms, and truncation. It compares the complete decoded records and literal window, and hashes both entire inputs before, at snapshot, and after analysis. No ledger is emitted on pin failure. `bounded_passed` concerns this comparison only; global `passed` remains false and the CLI returns 1 even on bounded success.

Run `python -m unittest discover -s experiments/v4160-opaque-14686-independent-ledger-turn34 -v`, also with `python -O`. The tests mutate actual encoded fields, test signed offsets, rejection and pin failures. No target instructions are executed.
