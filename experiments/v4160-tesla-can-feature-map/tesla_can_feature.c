/* Consolidated readable map of the TSL9 Tesla-vehicle / CAN command surface (v4.1.60).
 * Offline structural description only; a reading aid over the verified slices. Builds as C11
 * and C++17 (freestanding rv32imac). The module speaks its own BLE A7/A0/B0/C0 protocol; raw
 * Tesla CAN IDs are forwarded (C0) / aggregated (B0), not DBC-decoded in firmware.
 */
#include <stdint.h>

/* ---- BLE command codes (frame: 55 7F | cmd | len_hi | len_lo | payload | sum8) ---- */
enum tsl9_cmd {
    CMD_A0_INFO      = 0xA0,   /* version/info */
    CMD_A3_SETTING   = 0xA3,   /* setting snapshot (e.g. high-beam strobe byte30 bit6) */
    CMD_A7_CONTROL   = 0xA7,   /* body control: lock 22 / unlock 23 / seat 12-15,26-29 / stop 16 */
    CMD_B0_VEHICLE   = 0xB0,   /* vehicle-status / telemetry request */
    CMD_C0_CANSTREAM = 0xC0,   /* raw-CAN receive control */
};

/* ---- C0 CAN diagnostic-stream sub-commands (HARDWARE-LOG-PROTOCOL.md) ---- */
enum c0_sub { C0_STOP = 0, C0_RECEIVE_ALL = 1, C0_PAUSE = 2 /* len>1 => FILTER (C0 FF FF <ids>) */ };
/* FILTER mode (LE16 rec[2..3]): 0x1000 -> slot1, 0x2000 -> slot2, 0 -> slot0, else -> id-list banks */
enum c0_filter_bank { CAN_BANK0 = 0, CAN_BANK1 = 1, CAN_BANK2 = 2 }; /* id<=0x7FF / &0x1000 / &0x2000 */

/* ---- B0 vehicle-status aggregate fields (gauge.js decode; LIVE-CAN.md) ---- */
enum tsl9_gear { GEAR_P = 1, GEAR_R = 2, GEAR_N = 3, GEAR_D = 4 };  /* word bits 9..11 */
/* speed = word bits 0..8 (0 stationary, 511 invalid); soc = bits 24..30 (101..127 = n/a);
 * odometer = LE32(bytes4..7)>>6 /10 km; frunk = bit1; trunk = bit5. */

/* Verified readable slices (each with an rv.py differential test):
 *   v4160-14056-cmd-dispatch-entry-readable      0x14056 command classifier
 *   v4160-14056-cmd176-vehicle-status-readable   0xB0 rec[0]==1 fast path
 *   v4160-14056-b0-dispatch-readable             0xB0 jump-table sub-dispatch (0..4)
 *   v4160-14056-cmd192-can-stream-readable       0xC0 sub-command routing
 *   v4160-14056-can-rx-actions-readable          C0 STOP / RECEIVE-ALL
 *   v4160-14056-can-filter-router-readable       C0 FILTER prefix guard + mode router
 *   v4160-14056-can-filter-build-readable        C0 FILTER multi-ID 3-bank builder
 *   v4160-tesla-vehicle-signals-readable         B0 fields <-> community-DBC Tesla CAN signals
 *   v4160-dnd-handler-a204-readable (+ slices)   免打擾 / DND feature
 */
int tsl9_cmd_is_tesla_related(enum tsl9_cmd c) {
    return c == CMD_A7_CONTROL || c == CMD_B0_VEHICLE || c == CMD_C0_CANSTREAM;
}
