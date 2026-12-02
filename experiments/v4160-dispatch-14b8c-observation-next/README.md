# Dispatcher continuation 0x14b8c: static observation

This 16-byte interval is existing instruction-oriented assembly in `src/native/receive/ota_dispatch_14b8c.inc`, not newly discovered uncovered code or an independently callable function. It was excluded from the selected-spans measurement documented in `experiments/v4160-current-coverage-fresh-next/README.md`; exclusion from that particular graph does not mean no source exists.

The local reference image `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` is recorded under SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The 16 bytes at image offset 0xcb8c are `0547637527d1834704006385e70299cf`. A separate static check using the locally indexed rasm2 6.2.4 with RISC-V 32-bit and disassembly base 0x14b8c produced:

```text
li a4, 1
bleu s2, a4, 0x14098
lbu a5, 0(s0)
beq a5, a4, 0x14bc0
beqz a5, 0x14bb8
```

With unsigned 32-bit comparisons, if s2 <= 1 the branch goes to 0x14098 before any read. Otherwise, assuming the byte read succeeds, value 1 goes to 0x14bc0, value 0 to 0x14bb8, and other values fall through at 0x14b9c. Register and memory effects beyond this window, validity of s0, traps, incoming control flow, reachable states, ABI, and device behavior are not established by this static check. The bytes are shown as evidence, not a replacement source or a flashable image.

## Selected upstream static sites

The original-image bytes at 0x14446 are `9307900b6381f574`: rasm2 decodes `li a5,185; beq a1,a5,0x14b8c`. Thus, if that branch executes with a1=185, it targets this window. The 0x14066 bytes `aa8432843689` decode to `mv s1,a0; mv s0,a2; mv s2,a3`. One caller recorded in the existing CFG has bytes `83d6e108173600201306e6f983c5410a4e85efb0e060` at 0x8a36: `lhu a3,142(gp); auipc a2,0x20003; addi a2,a2,-98; lbu a1,164(gp); mv a0,s3; jal ra,0x14056`. Under this image-address model its computed a2 is 0x2000b9d8. Connecting these observations requires execution along a path preserving the relevant registers; no full-path or real-device reachability is claimed. Other callers or indirect edges are not excluded.

`test_static.py` pins the whole-image hash, checks these three byte windows, and independently extracts the selected BEQ/JAL targets and AUIPC/ADDI address. It includes three image mutations and one immediate-bit mutation each for BEQ/JAL. Run `python -B -m unittest discover -s experiments/v4160-dispatch-14b8c-observation-next -p test_static.py` and repeat with `-O`; both passed three tests. The compressed register moves and load semantics are byte-checked and cross-checked by rasm2, not separately interpreted by this test.
