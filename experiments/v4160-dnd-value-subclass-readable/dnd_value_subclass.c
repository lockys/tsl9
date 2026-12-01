/* Readable C for the DND (免打擾) value sub-class update from the live connection, v4.1.60.
 * Offline structural description only. Part of the 0xA204 DND handler (0xA254..0xA298).
 *
 * The DND "value" flag g_dnd_value ([gp+178]) is updated from the low two bits of connection
 * byte 9: sub = conn[9] & 3. conn = *(void**)(gp+84).
 *
 *   sub == 0 -> value = 0
 *   sub == 1 -> value = 1
 *   sub == 2 -> value unchanged
 *   sub == 3 -> value = provider_random_56() & 1   (provider table slot +56)
 *
 * The resulting value then drives the pending-request selector (see
 * experiments/v4160-dnd-request-select-readable). TSL9-internal DND state derived from the
 * connection link byte; NOT a decoded Tesla CAN-bus signal.
 */
#include <stdint.h>

extern uint8_t *g_conn;        /* *(uint8_t**)(gp+84) */
extern uint8_t  g_dnd_value;   /* [gp+178] */
extern uint32_t provider_random_56(void);   /* provider table slot +56 (0x40038) */

void dnd_update_value_from_conn_a254(void) {
    uint32_t sub = (uint32_t)(g_conn[9] & 3u);
    switch (sub) {
    case 0: g_dnd_value = 0; break;
    case 1: g_dnd_value = 1; break;
    case 2: break;                                       /* unchanged */
    default: g_dnd_value = (uint8_t)(provider_random_56() & 1u); break;  /* sub == 3 */
    }
}
