# TX entry and first-gate bounded execution

`scripts/verify-tx-guard-execution.py` compares the pinned 280-byte reference and native TX windows, then executes only their real instruction encodings from `0x8a56` to the first exit (`0x8a82`, `0x8a96`, or `0x8b6c`). Example, using local diagnostic images:

```sh
python scripts/verify-tx-guard-execution.py --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --native artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin
python -m unittest discover -s tests -p test_tx_guard_execution.py
```

This is an exact-encoding allowlist interpreter, not a general RISC-V emulator. It models RV32 register wrapping, the stack stores as ordered address/width/value events, and the one unsigned halfword load as a supplied value at `gp+0x96`. It does not model memory permissions, faults, MMIO or instruction timing. By default execution stops at the first exit; the optional overlength path executes its return leaf as described below. Unknown encodings, changed windows, invalid inputs and budget exhaustion fail closed. The existing digest pins identify the windows, not firmware provenance.

The legal-entry matrix checks 315 combinations including 1039/1040 and 32-bit high-bit boundaries, compares all registers, writes, PCs and instruction traces, and checks expected exit outcomes. As a narrower extension toward full-function execution, the overlength path also executes the pinned `c.jr ra` at `0x8b6c`: both models return to `ra & ~1`, preserve the input `a0`, and perform no writes. The return encoding and instruction budget are checked; this does not execute the other guards, length loop, resident calls, or normal return path. No RAM or resident-call model is supplied. An intentionally invalid direct entry at `0x8a7e` supplies `a4=a5=0xfffe`, `a0=0`: reference branches to `0x8a96`, native falls through to `0x8a82`. This illustrates the prerequisite established by the earlier conditional branch; it is not a supported call path. These finite tests do not prove full functional equivalence or hardware behavior, and do not access a device.
