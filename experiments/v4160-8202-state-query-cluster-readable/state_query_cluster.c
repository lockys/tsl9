/* Readable C for original v4.1.60 state-query/setter primitives at 0x8202 / 0x820C / 0x821E
 * (image base 0x8000). Three small helpers around the connection state and the gp[192..] slot
 * array (slots indexed 0..2, each a per-slot byte at gp[193 + idx]). Offline structural description.
 *
 *   0x8202() : return (uint8)[0x2000BEE1];           // a global state byte
 *   0x820C(idx) : if (idx <= 2) gp[193 + idx] = 0;   // clear one slot byte
 *   0x821E(idx) : readiness check ->
 *                 if (conn->flags4 & 8) return 0;     // conn = *(void**)(gp+84)
 *                 if (idx > 2) return 0;
 *                 return gp[193 + idx] < 3 ? 1 : 0;
 */
#include <stdint.h>

extern uint8_t  g_state_byte;    /* [0x2000BEE1] */
extern uint8_t  g_slot[];        /* gp[192..]; per-slot byte at [193 + idx] */

typedef struct { uint8_t pad0[4]; uint8_t flags4; } conn_t;
extern conn_t *g_conn;           /* *(conn_t**)(gp+84) */

uint32_t state_byte_8202(void) {
    return g_state_byte;
}

void slot_clear_820c(uint32_t idx) {
    if (idx <= 2u) {
        g_slot[193u + idx - 192u] = 0;   /* byte at gp[193 + idx] */
    }
}

uint32_t slot_ready_821e(uint32_t idx) {
    if (g_conn->flags4 & 8u) {
        return 0;
    }
    if (idx > 2u) {
        return 0;
    }
    return (g_slot[193u + idx - 192u] < 3u) ? 1u : 0u;
}
