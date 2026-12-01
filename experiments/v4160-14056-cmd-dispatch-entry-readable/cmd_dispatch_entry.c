/* Readable C for the ENTRY CLASSIFIER of original v4.1.60 function 0x14056 (image base 0x8000).
 * Offline structural description only.
 *
 * 0x14056 is a large (1008-instruction) monolithic command dispatcher with a 192-byte frame,
 * entered as 0x14056(a0, cmd=a1, a2, a3). This file reconstructs only its top-level routing
 * prologue (0x14056..0x140BA plus the cmd>85 sub-check at 0x140A6): how the command byte `cmd`
 * selects the next stage. The individual stages are separate slices reconstructed later.
 *
 * Saved on entry: s1=a0, s0=a2, s2=a3.
 *
 *   cmd in {69, 82, 83, 85, 87}  -> 0x1408E: tail sub_9c4a(s1, cmd, s0, s2); return
 *   cmd == 168                   -> continue at 0x14122 (table-A stage)
 *   cmd  > 168                   -> continue at 0x140DC (high-command stage: 173/174/...)
 *   anything else                -> continue at 0x140BA (jump-table dispatch stage)
 */
#include <stdint.h>

enum dispatch_route {
    ROUTE_SUB_9C4A = 0,   /* 0x1408E: forwarded to 0x9C4A */
    ROUTE_STAGE_14122,    /* cmd == 168 */
    ROUTE_STAGE_140DC,    /* cmd  > 168 */
    ROUTE_TABLE_140BA,    /* default jump-table dispatch */
};

enum dispatch_route cmd_dispatch_route_14056(uint32_t cmd) {
    cmd &= 0xFFu;
    if (cmd == 69u || cmd == 82u || cmd == 83u || cmd == 85u || cmd == 87u) {
        return ROUTE_SUB_9C4A;
    }
    if (cmd == 168u) {
        return ROUTE_STAGE_14122;
    }
    if (cmd > 168u) {
        return ROUTE_STAGE_140DC;
    }
    return ROUTE_TABLE_140BA;
}
