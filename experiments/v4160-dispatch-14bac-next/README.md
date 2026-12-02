# v4.1.60 0x14bac bounded model

Offline instruction semantics only. No claim about device behavior, ABI, reachability, or execution of a callee or downstream instruction. Input registers represent an arbitrary state at 0x14bac, not the state produced by the preceding call. The image address base used here is 0x8000.

## Evidence

Read-only `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` SHA-256: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Original bytes at file offset 0xcba8 (PC 0x14ba8): `ef 20 b0 7e 83 47 14 00 e1 c7 ef e0 2f cd 91 a0`.

`verify.py` extracts and decodes the fields directly from these bytes, checking:

- 0x14ba8: `jal ra, 0x17b92` (not part of the model execution).
- 0x14bac: `lbu a5, 1(s0)`; address arithmetic wraps modulo 2^32 and the byte is zero-extended.
- 0x14bb0: `c.beqz a5, 0x14c78`; nonzero fallthrough is 0x14bb2. The model stops at either resulting PC.

A callback supplies a synthetic byte and must not modify PC or registers through any alias. Under that restriction an absent or failed read returns failure and leaves PC and registers unchanged; callback effects are not rolled back. This is the model's failure contract, not a claim about a hardware load fault. All registers other than a5 remain unchanged on success. No memory mapping or calling convention is implied.

## Reproduction and results

Windows commands, from repository root (the test uses the system temporary directory for all compiler outputs, and no `rasm2 -o`):

```
sha256sum firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
"C:/Users/locky/Tools/radare2/bin/rasm2.exe" -a riscv -b 32 -d ef20b07e83471400e1c7efe02fcd91a0
"C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe" -B experiments/v4160-dispatch-14bac-next/verify.py
"C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe" -B -O experiments/v4160-dispatch-14bac-next/verify.py
```

Both Python runs passed: C11 and C++17, each at `/Od` and `/O2`, 2,560 cases per build (256 byte values × five base addresses × success/failure), including wrap at 0xffffffff, checking all 32 registers, PC, status, and read address. Each build's baseline mismatch count was 0; five negative controls (wrong address, signed load, inverted branch, wrong fallthrough, mutated state on failed read) produced respectively 2560, 640, 1280, 1275, 1280 mismatches. Invalid byte decodes were rejected in both runs. The test uses explicit checks rather than Python `assert` so `-O` does not disable them.

The Visual Studio environment setup printed `vswhere.exe` not found warnings; nevertheless all compiler invocations and tests succeeded. `rasm2` prints offsets relative to the beginning of the provided byte stream; `verify.py` independently computes absolute targets from encoded immediate fields.
