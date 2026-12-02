# 0x14b8c bounded offline semantic projection

The read-only image `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` is checked against whole-BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Its 16-byte window `[0x14b8c, 0x14b9c)` must equal `0547637527d1834704006385e70299cf`; three in-memory image mutations test hash rejection. The existing assembly transcription `src/native/receive/ota_dispatch_14b8c.inc` documents the same instructions and branch destinations.

`model.c` projects the complete 32-register RV32 state and returns the next PC. Entry x0 must be zero. It sets a4 to 1; unsigned s2 <= 1 exits at 0x14098 without reading; otherwise the callback reads one byte at s0, puts it in a5, and exits at 0x14bc0 for 1, 0x14bb8 for 0, or 0x14b9c otherwise. The callback must be valid for the read path, return successfully, and neither modify the register array nor cause other modeled-state effects; no stores or further instructions are executed. There is only one possible read, at 0x14b92; tests record its PC, address and value in order. Addresses 0 and 0xffffffff are exercised; this instruction uses offset zero, so no address addition wraps in this window.

`verify.py` hand-decodes the image window's limited RV32I/C instruction subset, rejects unsupported instructions, and compares every register, next PC, and ordered read events against the C model. It tests all 256 byte values for s2 = 0, 1, 2, 0xffffffff and three base addresses, 3,072 cases per language. Decoder instruction mutations and six separately compiled C semantic mutations are negative controls; their expected mismatch counts are checked exactly. These controls are selected examples, not exhaustive mutation coverage. The C callback event PC is supplied by the test rather than observed from native firmware execution. Builds use an automatically removed system temporary directory; the compiler and environment are not pinned or sandboxed. The script uses the local Visual Studio 2022 Build Tools vcvars64.bat path and Python ctypes; no Python `assert` is used.

Run on the configured Windows host:

```
python -B experiments/v4160-dispatch-14b8c-semantic-next/verify.py
python -O -B experiments/v4160-dispatch-14b8c-semantic-next/verify.py
```

Both runs passed C11 and C++17 baselines and rejected all negative controls. This is an offline synthetic model, not a proof of actual reachability, readable memory, MMIO semantics, traps, asynchronous effects, firmware provenance, or hardware behavior. Both implementations and the fixture can share human errors; this is not an external hardware oracle.
