# V4.1.60 `0xd000` bounded context

This offline experiment pins `analysis/settings-state-inputs-2026-10-25/evidence.json` (SHA-256 `e747ee3a288bc424015e5291b2aa7c37f73d334141b4b426bad63e2d6025f5d0`) and `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`). It checks each recorded instruction start from `0xcff4` through `0xd02c`, including the entire last instruction, so the checked byte interval is `[0xcff4, 0xd030)`. `verify.py` contains the exact byte and recorded disassembly table and checks its contiguous rows against both inputs. The mapping assumes the recorded linear image base `0x8000`. The selection checks recorded starts in `0xcff4..0xd02c`; it does not reject every additional instruction record that overlaps the window.

## Recorded local flow (static interpretation)

- At `0xcff4` load byte `7(s0)` into `a0`, then call nominal `0xa00c` at `0xcff8`. If it returns to `0xcffc`, a **fresh** `lbu a0, 7(s0)` occurs; the earlier value must not be assumed unchanged across the call. The call may modify memory and may not return.
- At `0xd000`, `auipc a5, 0x1ffff`; at `0xd004`, `lbu a5, -187(a5)` reads nominal `0x2000bf45` and **clobbers a5** with the loaded byte. At `0xd008`, equality with the fresh `a0` branches to nominal `0xd040`, bypassing the store in this local path.
- On the unequal fallthrough, `0xd00c` recomputes the base with a new `auipc a5, 0x1ffff`; `0xd010` stores `a0` as a byte at nominal `0x2000bf45` using displacement -199. The `0xd000` AUIPC cannot directly supply that store's base: `0xd004` overwrites its register. These are distinct PC-relative pairs.
- `0xd014`/`0xd018` read nominal `0x2000bf44`. At `0xd01e` a value other than 4 branches to `0xd026`; otherwise `0xd022` calls nominal `0xf9ec`. That call may modify memory and may not return. If it returns, execution continues at `0xd026`, loads `s0` and `ra` from the current stack and increments `sp`, then at `0xd02c` jumps to nominal `0x13c4e`. Actual restoration requires the expected stack pointer and saved words to remain intact.

All addresses above are **nominal**, contingent on the recorded base and mapping; no physical memory map, runtime reachability, concurrency behavior, complete access inventory, callee behavior, or meaning of either byte is established. Matching pinned bytes and recorded disassembly anchors the evidence; it is **not semantic proof** of the interpretation or of any source implementation. No target execution is performed.

## Reproduce

From this directory, with Python 3 (tested with 3.11.15; other versions have not been verified):

```sh
python -B verify.py
python -B -m unittest -v test_verify
python -B -O -m unittest -v test_verify
```

Tests include missing and changed inputs and cross-check failures with synthetic in-memory modified inputs; no input files are modified. `-B` prevents Python cache writes. Reads are bounded to 1 MiB for evidence and 76,800 bytes for the BIN, plus one byte to detect excess. Use trusted regular files: a special stream may still block.
