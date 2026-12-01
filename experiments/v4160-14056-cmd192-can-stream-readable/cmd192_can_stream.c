/* Readable C for command 0xC0 (192) — CAN diagnostic-stream control, v4.1.60.
 * Offline structural description only. Entry at the 0xC0 arm of the 0x14056 dispatcher (0x1447A).
 *
 * This is the firmware side of the "receive CAN" protocol documented in
 * tsl9-morphe/tsl9-updater/HARDWARE-LOG-PROTOCOL.md: the phone sends a C0 frame whose payload
 * selects a CAN-receive mode. s0 = payload record, s2 = payload length, s1 = handle.
 *
 *   len == 1:
 *     rec[0] == 0 -> STOP stream            (0x147AE)   // C0 00
 *     rec[0] == 1 -> RECEIVE ALL CAN IDs     (0x147C6)   // C0 01
 *     rec[0] == 2 -> PAUSE: report_13ba6(s1,2); reset slots 0,1,2 via 0x12AA0  // C0 02
 *     else        -> ignore (return)
 *   len != 1  -> FILTER (selected IDs)       (0x147E4)   // C0 FF FF <ids...>
 *
 * (The dispatcher arm also routes cmd 193 -> 0x1499A and cmd 208/240 elsewhere; this slice
 *  covers cmd == 192.) C0 is raw Tesla-CAN passthrough control; the raw IDs are not decoded
 *  here (see experiments/v4160-tesla-vehicle-signals-readable).
 */
#include <stdint.h>

extern void report_13ba6(uint32_t handle, uint32_t sel);
extern void reset_12aa0(uint32_t slot);

enum c0_mode { C0_STOP = 0, C0_RECEIVE_ALL = 1, C0_PAUSE = 2, C0_FILTER = 3, C0_IGNORE = 4 };

enum c0_mode cmd192_can_stream_1447a(uint32_t handle /*s1*/, const uint8_t *rec /*s0*/,
                                     uint32_t len /*s2*/) {
    if (len != 1u) {
        return C0_FILTER;                 /* multi-byte: selected-ID filter (0x147E4) */
    }
    switch (rec[0]) {
    case 0: return C0_STOP;               /* 0x147AE */
    case 1: return C0_RECEIVE_ALL;        /* 0x147C6 */
    case 2:
        report_13ba6(handle, 2u);         /* pause: report then clear three stream slots */
        reset_12aa0(0u);
        reset_12aa0(1u);
        reset_12aa0(2u);
        return C0_PAUSE;
    default:
        return C0_IGNORE;                 /* unknown subcommand -> return */
    }
}
