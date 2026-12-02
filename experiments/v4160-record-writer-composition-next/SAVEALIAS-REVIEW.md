# SAVEALIAS: offline trace review

This is a manual review of the synthetic `savealias` case, not a device trace or an independent CPU execution. A researcher derived a 41-access sequence from the case inputs and existing instruction descriptions and cross-checked it with the existing bounded projections without importing `trace_fixtures.py`. This note documents selected operations; `SAVEALIAS-LEDGER.md` transcribes all 41 events and groups their derivation by stage, but is not an independent emulator. Those descriptions and projections may share interpretation errors; the full ordered fixture's independent derivation is not established by this review.

The input image is 76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The case uses post-prologue `sp=0x40006558`, `record=0x2000`, `gp=0x3000`, status `0x04000000`, and a synthetic indirect provider returning normally. The writer receives `a0=0x40006400`, `a1=sp+12=0x40006564` and selects bank 0. The same synthetic memory addresses are then used both as stack and as peripheral-bank storage; no real hardware alias is asserted.

| Operation | Address | Value |
|---|---:|---:|
| Save `s0` at `sp+40` | `0x40006580` | `0x11223344` |
| Save `ra` at `sp+44` | `0x40006584` | `0x55667789` |
| Writer reads then masks bank word at `a0+384` | `0x40006580` | `0x11223344` → `0` |
| Writer packs `0x1234 << 21` modulo 2³² | `0x40006580` | `0x46800000` |
| Writer replaces low nibble with `0x56 & 0xf` | `0x40006584` | `0x55667789` → `0x55667780` → `0x55667786` |
| Writer sets bit 0 | `0x40006580` | `0x46800001` |
| Restore loads `ra`, then `s0` | `0x40006584`, `0x40006580` | `0x55667786`, `0x46800001` |

Under the model's assumptions, restore advances `sp` by 48 to `0x40006588` and the return target is `0x55667786`. See `test_composition.py` for the exact seed and boundary assertions, `trace_fixtures.py` for the full ordered fixture, and `../v4160-peripheral-bank-next/{next,branch,tail,pack}_notes.md` for the separately documented instruction slices.

`test_savealias_static.py` separately checks 29 selected original instruction rows using rasm2, including the stack saves, masked writes and restore. It verifies the full BIN identity and tests per-byte corruption of those instruction windows, malformed or altered decoder output, and missing-tool failure. This is static disassembly, not an independent execution of the trace or verification of every instruction on the path. It requires `rasm2` on PATH or the `RASM2` environment variable pointing to the executable; unavailable tools fail the test.

These results assume a successful synthetic status read, sparse zero-filled RAM, successful accesses, no asynchronous effects, and normal return with the modeled preserved registers. They do not establish that the stack address, provider behavior, register preservation, MMIO semantics, or alias is reachable on an actual device.
