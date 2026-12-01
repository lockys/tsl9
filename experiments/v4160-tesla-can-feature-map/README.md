# Tesla-vehicle / CAN command surface — consolidated readable map

Capstone reading aid for the TSL9 firmware's Tesla-related command surface. `tesla_can_feature.c`
builds as C11 and C++17 (verified this turn) and names the BLE command codes, the C0 CAN-stream
sub-commands and filter banks, and the B0 vehicle-status aggregate fields, with a map to every
verified readable slice.

## Command codes
A0 info · A3 setting · **A7 body control** (lock 22/unlock 23, seat 12-15/26-29, stop 16) ·
**B0 vehicle-status** · **C0 raw-CAN receive control**.

## C0 CAN stream (HARDWARE-LOG-PROTOCOL.md)
`C0 00` stop · `C0 01` receive-all · `C0 02` pause · `C0 FF FF <ids>` filter
(mode 0x1000→slot1, 0x2000→slot2, 0→slot0, else→id-list binned into 3 banks: id<=0x7FF / &0x1000 / &0x2000).

## B0 vehicle fields (gauge.js / LIVE-CAN.md)
gear bits9..11 (1=P,2=R,3=N,4=D) · speed bits0..8 (0=stationary,511=invalid) ·
SoC bits24..30 · odometer LE32(4..7)>>6/10 km · frunk bit1 · trunk bit5.

## Verified slices (rv.py differential tests)
cmd classifier 0x14056 · B0 rec0==1 0x144F8 · B0 jump-table 0x14512 · C0 routing 0x1447A ·
C0 STOP/RECV-ALL 0x147AE/0x147C6 · C0 FILTER router 0x147E4 · C0 FILTER bank builder 0x14848 ·
signal reference (B0↔community-DBC) · 免打擾/DND 0xA204 (+ slices).

## Boundary
Firmware forwards raw Tesla CAN (C0) and aggregates vehicle status (B0); it does not DBC-decode
raw CAN IDs — that is app-side. Precise raw-ID↔Tesla-signal mapping needs a live capture
(`latest-hardware.jsonl`). Offline static analysis only; no hardware accessed.
