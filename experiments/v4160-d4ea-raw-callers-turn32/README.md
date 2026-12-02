# Raw direct-transfer candidates to 0xd4ea

Run the indexed Python interpreter with `-B experiments/v4160-d4ea-raw-callers-turn32/survey.py` (optionally `-O`). The script reads the actual decoded reference BIN at base `0x8000`, checks its full pinned SHA-256 before, during, and after analysis, and emits no result on read, pin, or analysis failure. A successful scan reports `scan_completed: true`, but deliberately retains global `passed: false` and exit status 1. Run tests with `-B -m unittest discover -s experiments/v4160-d4ea-raw-callers-turn32 -v`, also with `-O`.

The observed raw matches are JAL at `0x13a9a` (`ef901fa5`, rd=1) and `0x146a8` (`ef803fe4`, rd=1), both targeting `0xd4ea`. The latter is the independently transcribed positive. The caller-site tag uses the previously surveyed opaque interval `[0x14056, 0x14c8a)`; it does not classify the target or establish an instruction boundary.

The sweep considers every aligned two-byte offset, including overlapping encodings and data. These are candidates, not established callers or reachability. Only RV32 JAL, C.JAL and C.J direct encodings are considered; indirect transfers including AUIPC/JALR are not covered, so this is not a completeness proof. No firmware or hardware is executed.
