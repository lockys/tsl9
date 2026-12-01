# Tesla vehicle-signal naming reference (免打擾/車控相關) — grounded mapping

> **Status (2026-12-01): accepted as the final grounding.** Per the user's decision, this
> evidence-based mapping (column A in-repo TSL9 evidence; column B community-DBC reference) is the
> intended endpoint for "特斯拉相關 CAN signal 可讀化". No live `latest-hardware.jsonl` capture is
> required; the firmware forwards/aggregates CAN rather than DBC-decoding it, so raw-ID↔signal
> precision beyond this stays reference-only by design.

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
| `vehicle_gear` | B0 LE32(bytes0..3) bits 9..11; **1=P, 2=R, 3=N, 4=D** (gear byte RAM `0x2000BF40`) | VEHICLE-CONTROLS; LIVE-CAN gauge.js; feature.c |
| `control_admit_gate` | admit control only when stationary + Park | VEHICLE-CONTROLS "等待…P 檔、車速 0" |
| `soc_ui` | B0 word bits 24..30 (`RightBottom[0]` %); 101..127 = not provided | LIVE-CAN gauge.js |
| `odometer` | B0 LE32(bytes4..7) >>6 /10 (km) | LIVE-CAN gauge.js (≥8 bytes) |
| `frunk_open` / `trunk_open` | B0 word bit1 / bit5 (`frunkIsOpen`/`trunkIsOpen`) | LIVE-CAN gauge.js |
| `b0_poll` / `c0_raw` | B0 aggregate (~1 Hz) / C0 raw CAN passthrough (IDs kept raw) | LIVE-CAN |

B0 request/stream over FFF0/FFF1 frame `55 7F | cmd | len_hi | len_lo | payload | sum8`;
C0 diagnostic stream: `C0 01` receive-all, `C0 FFFF <ids>` filter, `C0 00` stop; response `C0`
frames carry `id = bytes[0..1]`, then ≤8 data bytes (HARDWARE-LOG-PROTOCOL.md).
| control commands | A7=167 door lock 22 / unlock 23; seat 26-29 & 12-15; stop 16; A3 byte30 bit6 high-beam strobe | VEHICLE-CONTROLS (BLE payloads, not CAN frames) |

## B. Tesla vehicle-bus CAN signals (reference only)
Sourced from public Tesla-CAN projects — `hypery11/flipper-tesla-fsd` and
`tuncasoftbildik/tesla-can-mod` — both compiled from the community DBCs **commaai/opendbc**,
**joshwardell/model3dbc**, **onyx-m2/onyx-m2-dbc**. Both are **different, direct-CAN devices**
(Flipper / ESP32 on the diagnostic port), not the TSL9 BLE module. Vehicle-state readouts that
correspond to the concepts in A:
| CAN ID | Signal (name) | Bit layout | Concept |
|---|---|---|---|
| 0x257 | `DI_vehicleSpeed` (DI_SPEED) | — | speed ↔ `vehicle_speed_raw` |
| 0x132 | `DI_vehicleSpeed` / `BMS_hvBusStatus` (pack V/I, packVoltage bits0-15 ×0.01V) | bit12 l12 ×0.08 -40 | speed / pack HV |
| 0x229 / 0x118 | SCCM gear / `SCCM_parkButtonStatus` | byte2 bits1:0 | gear ↔ `vehicle_gear` / Park |
| 0x292 | `BMS_socUI` | bits 10-19, factor 0.1% | SoC ↔ `soc_ui` (bit layout cross-confirmed by both repos) |
| 0x33A | `UI_ratedConsumption` / car SoC | bits 32-41 ×0.625 | SoC / consumption |
| 0x312 | `BMS_thermalStatus` (packTMin bits44-52 ×0.25 -25) | — | battery thermal |
| 0x212 | `BMS_status` (precondition flags) | — | preconditioning |
| 0x3F5 | VCFRONT_lighting / `VCFRONT_hazardLightRequest` | byte0 bits7:4 | lights ↔ high-beam strobe |
| 0x249 | SCCM_highBeamStalk / turnIndicator / washWipe | bit12 l2 / bit16 l3 / bit14 l2; CRC `(0x49+0x02+d1+d2)&0xFF` | stalk/lights |
| 0x129 | steering angle | — | steering (Live tab) |
| 0x318 | OTA state | — | update status |
| 0x370 | EPAS `handsOnLevel` ("nag killer") | NAG_TORQUE_RAW 1870..2230 | AP nag — closest to "do-not-disturb", **unrelated to TSL9 免打擾** |
| 0x399 | `ISA_chime` (chime suppression) | — | chime — also a "quiet"-type FSD feature, not TSL9 免打擾 |
| 0x3FD / 0x3F8 / 0x331 / 0x7FF | DAS/GTW autopilot & config (FSD; AP_CONTROL nag bit19, FSD bits46/60) | mux/bit layouts | FSD-specific; no TSL9 correspondence |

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

## C. Upgrading inferred → measured with a live CAN log (optional)
The app already captures CAN (`HARDWARE-LOG-PROTOCOL.md`, `LIVE-CAN.md`): the Live-Data tab's
"開始 CAN 接收／記錄" sends `C0 01`/`C0 FFFF <ids>` and writes `latest-hardware.jsonl`
(timestamped, ≤5 min / 10000 rows, VIN/UID/auth and 7DF/7E0–7EF masked, manual export, no
upload). A de-identified capture would let these mappings be **measured** rather than inferred:
- **B0 validation**: log B0 in Park vs driving, at a few SoC levels, lights on/off, frunk/trunk
  open → confirm the bit fields above (gear codes, speed bits0..8, SoC bits24..30, bit1/bit5).
- **C0 correlation**: log C0 raw frames → match observed CAN IDs to the column-B Tesla signals
  (e.g. 0x257/0x132 speed, 0x292 SoC, 0x229 gear) to evidence the correspondence.

Scope/limits: this validates and names **data fields** (part 2); it does **not** decode firmware
**code** (static, reconstructed separately). Capture runs on the owner's own module/vehicle
(authorized); keep VIN/location/raw sensitive IDs masked as the logger already does. 免打擾 is a
module-internal feature and will not appear as a Tesla CAN signal.
