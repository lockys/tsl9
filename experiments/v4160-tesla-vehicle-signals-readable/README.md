# Tesla vehicle-signal naming reference (免打擾/車控相關) — grounded mapping

Goal "完全可讀化 / 特斯拉相關 CAN signal 可讀化 / 基於硬體規格". This names the vehicle fields
the TSL9 module surfaces and maps them to Tesla vehicle-bus CAN signals, keeping two clearly
separated sources:
- **(A) in-repo TSL9 evidence** — nameable for the firmware/module (`VEHICLE-CONTROLS.md`,
  `LIVE-CAN.md`, `experiments/tsl9-contract-model/src/feature.c`).
- **(B) external Tesla-CAN reference** — signal IDs/bit layouts from
  `github.com/hypery11/flipper-tesla-fsd` (GPL-3.0; credits commaai/opendbc), a **different,
  direct-CAN device** (Flipper/ESP32 over OBD-II / X179). TSL9 is **not proven** to decode these
  exact IDs; they are the vehicle-bus signals the module's aggregated data ultimately refers to.

## A. TSL9 module-surfaced fields (evidenced in this repo)
| Readable name | Module field | Evidence |
|---|---|---|
| `vehicle_speed_raw` | B0 status word bits 0..8 (9-bit); 0=stationary, 511=invalid | VEHICLE-CONTROLS; feature.c `rawspeed!=0 && rawspeed!=511` |
| `vehicle_gear` | B0 word bits 9..11; P==1; gear byte RAM `0x2000BF40` | VEHICLE-CONTROLS "檔位 bits9..11, P=1"; feature.c |
| `control_admit_gate` | admit control only when stationary + Park | VEHICLE-CONTROLS "等待…P 檔、車速 0" |
| `soc_ui` | B0 SoC field | LIVE-CAN gauge decode |
| `b0_poll` / `c0_raw` | B0 aggregate (~1 Hz) / C0 raw CAN passthrough (IDs kept raw) | LIVE-CAN |
| control commands | A7=167 door lock 22 / unlock 23; seat 26-29 & 12-15; stop 16; A3 byte30 bit6 high-beam strobe | VEHICLE-CONTROLS (BLE payloads, not CAN frames) |

## B. Tesla vehicle-bus CAN signals (reference, from flipper-tesla-fsd / opendbc)
Vehicle-state readouts that correspond to the concepts in A:
| CAN ID | Signal (name) | Bit layout (per fsd_handler.h) | Concept |
|---|---|---|---|
| 0x132 | `DI_vehicleSpeed` | bit12, len12, factor 0.08, offset -40 | speed ↔ `vehicle_speed_raw` |
| 0x132 | `DI_uiSpeed` | bit24, len8 | UI speed |
| 0x229 | SCCM gear / drive state | — | gear ↔ `vehicle_gear` |
| 0x118 | SCCM_parkButtonStatus | byte2 bits 1:0 | Park |
| 0x292 | `BMS_socUI` | bit10, factor 0.1% | SoC ↔ `soc_ui` |
| 0x33A | car SoC | — | SoC (UI) |
| 0x3F5 | VCFRONT_lighting / `VCFRONT_hazardLightRequest` | byte0 bits 7:4 | lights ↔ high-beam strobe |
| 0x249 | SCCM_highBeamStalk / turnIndicator / washWipe | bit12 l2 / bit16 l3 / bit14 l2; CRC `(0x49+0x02+d1+d2)&0xFF` | stalk/lights |
| 0x129 | steering angle | — | steering (Live tab) |
| 0x318 | OTA state | — | update status |
| 0x370 | EPAS `handsOnLevel` ("nag killer") | NAG_TORQUE_RAW 1870..2230 | AP nag — closest to "do-not-disturb", **unrelated to TSL9 免打擾** |
| 0x3FD / 0x3F8 / 0x331 / 0x7FF | DAS/GTW autopilot & config (FSD) | mux/bit layouts in header | FSD-specific; no TSL9 correspondence |

## 免打擾 / Do Not Disturb
There is **no Tesla CAN "Do Not Disturb" signal** in the reference. TSL9's 免打擾 is an
**internal module feature** (request-code scheduling from link bytes) — fully reconstructed and
verified in `v4160-dnd-handler-a204-readable` (+ slices). The Tesla 0x370 "nag killer" is an
Autopilot hands-on concept and is not the same thing.

## Discipline
Column A is grounded in TSL9 repo evidence and is safe to name on the firmware. Column B is an
external-device Tesla-CAN reference for correlation only; per the project policy
(`LIVE-CAN.md`: "未加入未核實的特定 CAN ID 名稱或訊號公式"), these IDs are **not** asserted as
TSL9 firmware decodes without a TSL9-specific spec. Facts/IDs cited from flipper-tesla-fsd
(GPL-3.0) and opendbc. Offline static analysis only; no hardware accessed.
