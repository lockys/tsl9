# Tesla vehicle-signal naming reference (免打擾/車控相關) — grounded mapping

Goal "完全可讀化 / 特斯拉相關 CAN signal 可讀化 / 基於硬體規格". This reference names the
**module-surfaced vehicle fields** the TSL9 firmware actually uses, strictly separating what is
evidenced in this repo from public Tesla-CAN reference that is NOT decoded by TSL9.

## A. Evidenced in-repo (nameable)
Source: `tsl9-morphe/tsl9-updater/VEHICLE-CONTROLS.md`, `LIVE-CAN.md`,
`experiments/tsl9-contract-model/src/feature.c`.

| Readable name | Firmware/module field | Evidence | Note |
|---|---|---|---|
| `vehicle_speed_raw` | B0 status word, bits 0..8 (9-bit) | VEHICLE-CONTROLS: "速度取 word bits0..8" | 0 = stationary; 511 (0x1FF) = invalid/unknown (feature.c `rawspeed!=0 && rawspeed!=511`) |
| `vehicle_gear` | B0 status word, bits 9..11 | VEHICLE-CONTROLS: "檔位 bits9..11, P=1" | P == 1; gear byte modelled at RAM `0x2000BF40` (feature.c) |
| `control_admit_gate` | `(speed==0 or invalid) && gear==P` | VEHICLE-CONTROLS: "等待…P 檔、車速 0" | module gates door/seat/light control on stationary + Park |
| `soc_ui` | B0 SoC field | LIVE-CAN gauge decode | battery % shown in Live tab |
| `b0_poll` / `c0_raw` | B0 aggregate (~1 Hz) / C0 raw CAN passthrough | LIVE-CAN.md | C0 IDs kept raw; **module does not label raw CAN IDs** |

`control` command mapping (phone→BLE, A7=167 / A3 / A0): door lock 22 / unlock 23; seat dirs
26/27/28/29 (main) & 12/13/14/15 (pass); stop 16; high-beam-strobe A3 byte30 bit6 — all from
VEHICLE-CONTROLS.md. These are **module command payloads**, not Tesla CAN frames.

## B. Public Tesla-CAN reference (NOT decoded by TSL9 — do not assert)
Source: `hypery11/flipper-tesla-fsd` (credits commaai/opendbc). That project is a **different,
direct-CAN device** (Flipper/ESP32 over OBD-II/X179). IDs below are provided only so a reader
can correlate concepts; TSL9 does **not** decode these and no TSL9-specific CAN spec maps its
fields to them:
- 0x257 vehicle speed; 0x33A car SoC; 0x292 BMS (BMS_socUI bit10, 0.1%); 0x129 steering angle;
  0x318 OTA state; 0x370 EPAS handsOnLevel ("nag killer" — closest concept to a "do-not-disturb"
  but unrelated to TSL9's internal 免打擾 feature).
- No "Do Not Disturb" Tesla CAN signal exists in that reference; TSL9's 免打擾 is an internal
  module feature (see `v4160-dnd-handler-a204-readable`), not a vehicle CAN signal.

## Discipline
Per the project's standing policy (`LIVE-CAN.md`: "未加入未核實的特定 CAN ID 名稱或訊號公式"),
column A names are grounded in in-repo evidence; column B stays reference-only. Assigning
column-B signal names to TSL9 firmware fields would require a TSL9-specific hardware spec, which
is not present in memory or this repo. Offline static analysis only.
