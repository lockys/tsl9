# v4.1.60 outer-path static and next-PC controls

This separate, offline test suite covers guest addresses `[0xc832, 0xc852)` from `experiments/v4160-c7e8-expiry-c-next/OUTER-PATH-STATIC.md`. File offset zero maps to guest `0x8000`. It reads `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` and requires SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` before testing.

`test_rasm2.py` compares all 11 fixed address/width/byte/mnemonic/operand tuples with both the image and live indexed `C:\Users\locky\Tools\radare2\bin\rasm2.exe` (`-a riscv -b 32 -s 0xc832 -D`). The fixed expectations are specified separately from live output, but the prior static report also used rasm2: this is not a second independent disassembler. Negative controls mutate each fixed byte position or each parsed mnemonic/operand, and check the specific mismatch; missing/extra rows and a missing tool also fail explicitly.

`test_flow.py` imports the actual local hand decoder at `experiments/v4160-c7e8-outer-expiry-next/oracle.py` without changing that directory. It collects snapshots with synthetic provider responses (`ret8202=0`, outer record byte 2 zero/nonzero), then executes one instruction per replay. Live validated rasm2 rows determine the expected next PC and link. For each actual outer-record input, it also checks the natural pre-branch `a5` and subsequent PC: byte 2 equal to `0` gives `a5=0` and `0xc852`, while byte 2 equal to `1` gives `a5=1` and `0xc842`. It checks `beqz` at `0xc840` with `a5=0,1,0xffffffff` (taken `0xc852`, fallthrough `0xc842`) and JAL target/link pairs `0xc838 -> 0x82a8 / 0xc83c`, `0xc848 -> 0xfaf8 / 0xc84c`, `0xc84e -> 0xfa7c / 0xc852`. Decoder inversion, target +2 and link +2 controls must raise the corresponding next-PC or link mismatch, not an unrelated failure.

Run from repository root (Python and indexed rasm2 required):

```text
python -B experiments/v4160-c7e8-outer-control-next/test_rasm2.py
python -B experiments/v4160-c7e8-outer-control-next/test_flow.py
python -B -O experiments/v4160-c7e8-outer-control-next/test_rasm2.py
python -B -O experiments/v4160-c7e8-outer-control-next/test_flow.py
```

All four commands passed in this environment: three static tests and three flow tests in each mode. `-B` avoids writing bytecode in the neighboring directory. The flow suite depends on that separately edited oracle's current interface and implementation; incompatible future edits fail rather than silently skip.

These are bounded local interpreter checks against static disassembly, **not independent execution** of the firmware, an emulator comparison, or hardware testing. Snapshot reachability is only under the oracle's synthetic stubs and chosen inputs. They do not establish real provider behavior, register preservation, runtime reachability, device state, or full firmware equivalence. No original binary or source is modified and no hardware is accessed.
