# Detailed Tesla hardware & CAN info from the module

Adds a consolidated, read-only view of what the TSL9 module already exposes, plus an **opt-in,
reference-only** decode of well-known Tesla CAN IDs. No new BLE commands are issued; this only
formats/annotates already-received A0/B0/C0 data.

## Pieces
- `DeviceInfoSnapshot` (A0): hardware byte, bluetooth/application version prefixes, normal mode.
- `LiveVehicleData.Snapshot` (B0 aggregate): gear (1=P/2=R/3=N/4=D), 9-bit speed (0=stationary,
  511=invalid), battery %, odometer, frunk/trunk, cabin/ambient/pack.
- `LiveVehicleData.CanFrame` (C0 raw): per-ID DLC, count, average Hz, age, raw bytes (opt-in).
- `TeslaCanReference`: optional decode of a curated set of known Tesla CAN IDs
  (0x292 BMS_socUI, 0x33A UI_ratedConsumption, 0x312 BMS_packTMin, 0x118 park, …) into named
  signals. **Every signal is flagged `verified=false` and carries its community-DBC source**
  (opendbc / model3dbc / onyx-m2, via hypery11/flipper-tesla-fsd and tuncasoftbildik/tesla-can-mod).
- `TeslaInfoReport`: formats device + B0 + C0 (+ optional reference decode) into one text report.

## Policy (unchanged)
Default behaviour still shows raw C0 without labels (LIVE-CAN.md: "不把未知 CAN ID 當作已知車輛訊號").
Reference decode appears **only** when the user opts in (the existing "show bytes" toggle), is
always labelled `[reference/unverified: <source>]`, never decodes diagnostic IDs (7DF/7E0-7EF),
and emits nothing for unknown IDs (no guessing). The module forwards raw CAN; it does not decode
signals, so these names are correlation aids, not confirmed vehicle data — confirm on your own car.

## Verification
`tests/TeslaCanReferenceTests.java` (JVM, no framework) checks the little-endian bit math and
scaling for each known signal, the diagnostic/unknown/short-frame masking, and that the report
hides the reference decode by default and shows it (labelled) only on opt-in. 13 checks pass.
