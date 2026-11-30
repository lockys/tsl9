/* Readable C for original v4.1.60 function at 0xF0D0..0xF148 (image base 0x8000).
 * A connection-role state-change handler. It classifies the high nibble of conn[4] into a 1-bit
 * state (via a bitmask over the valid roles), and on a change latches it at 0x2000BFA7 and emits an
 * event code through 0x167A6 (93 when becoming active, 92 when becoming inactive), running extra
 * handlers per transition. Offline structural description only.
 *
 *   0xF0D0(conn):
 *     role = conn[4] >> 4;                       // 0..15
 *     if ((uint8)(role - 1) > 14) return;        // role must be 1..15
 *     new = (role == 15) ? 0 : (((1 << role) & 0x6ADA) ? 1 : 0);
 *     if ([0x2000BFA7] == new) return;           // no change
 *     [0x2000BFA7] = new;
 *     if (new != 0) { sub_b254(0); sub_de82(100); tail dispatch_167a6(93); }
 *     else { if (role != 10 && role != 15) sub_b520(); tail dispatch_167a6(92); }
 */
#include <stdint.h>

#define ROLE_MASK 0x6ADAu

extern uint8_t  g_roleState;   /* [0x2000BFA7] */

typedef struct {
    void (*sub_b254)(uint32_t a);          /* 0xB254 */
    void (*sub_de82)(uint32_t a);          /* 0xDE82 */
    void (*sub_b520)(void);                /* 0xB520 */
    void (*dispatch_167a6)(uint32_t code); /* 0x167A6 */
} role_env_t;

void role_state_change_f0d0(const role_env_t *e, const uint8_t *conn) {
    uint32_t role = (uint32_t)(conn[4] >> 4);
    if ((uint8_t)(role - 1u) > 14u) {
        return;                            /* role out of 1..15 */
    }
    uint32_t newstate = (role == 15u) ? 0u : (((1u << role) & ROLE_MASK) ? 1u : 0u);
    if (g_roleState == (uint8_t)newstate) {
        return;                            /* unchanged */
    }
    g_roleState = (uint8_t)newstate;

    if (newstate != 0u) {
        e->sub_b254(0);
        e->sub_de82(100);
        e->dispatch_167a6(93);             /* tail */
    } else {
        if (role != 10u && role != 15u) {
            e->sub_b520();
        }
        e->dispatch_167a6(92);             /* tail */
    }
}
