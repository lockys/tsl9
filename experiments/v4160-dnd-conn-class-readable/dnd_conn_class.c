/* Readable C for the DND (免打擾) branch-class update from the live connection, v4.1.60.
 * Offline structural description only. Part of the 0xA204 DND handler (0xA234..0xA294).
 *
 * The DND "branch" classifier byte g_dnd_branch ([gp+180]) is updated from the top two bits of
 * connection byte 4: cls = conn[4] >> 6. conn = *(void**)(gp+84).
 *
 *   cls == 0 -> branch = 0
 *   cls == 1 -> branch = 1
 *   cls == 2 -> branch = toggle (branch = (branch == 0) ? 1 : 0)
 *   cls == 3 -> branch = 3
 *
 * The resulting branch then drives the pending-request selector (see
 * experiments/v4160-dnd-request-select-readable). This is TSL9-internal DND state derived from
 * the connection link byte; it is NOT a decoded Tesla CAN-bus signal.
 */
#include <stdint.h>

extern uint8_t *g_conn;        /* *(uint8_t**)(gp+84) */
extern uint8_t  g_dnd_branch;  /* [gp+180] */

void dnd_update_branch_from_conn_a234(void) {
    uint32_t cls = (uint32_t)(g_conn[4] >> 6);   /* top 2 bits of connection byte 4 */
    switch (cls) {
    case 0: g_dnd_branch = 0; break;
    case 1: g_dnd_branch = 1; break;
    case 2: g_dnd_branch = (uint8_t)(g_dnd_branch == 0); break;  /* toggle */
    default: g_dnd_branch = 3; break;                            /* cls == 3 */
    }
}
