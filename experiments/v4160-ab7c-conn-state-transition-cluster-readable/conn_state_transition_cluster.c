/* Readable C for original v4.1.60 functions 0xAB7C, 0xABC4, 0xABF2 and 0xABFC
 * (image base 0x8000). Offline structural description only.
 *
 * 0xAB7C applies a connection-state transition, emitting a direction-dependent event when the
 * link is in the queryable state. 0xABC4 is its gated caller driven by a link field. 0xABF2
 * and 0xABFC are leaf status getters. 0x8202 is the state-query predicate, 0x167A6 the event
 * dispatch, 0x13C4E a follow-up handler.
 *
 *   0xAB7C(new_state):
 *     cur = [0x2000BEE8];
 *     if (cur == new_state) return 0;            // unchanged
 *     if (query_8202()) {
 *         dispatch_167a6(new_state < cur ? 150 : 151);   // 150 = down, 151 = up
 *     }
 *     [0x2000BEE8] = new_state;
 *     return 1;
 *
 *   0xABC4(link):
 *     if ([0x2000BEE0] != 0) return;             // gated off
 *     ns = (((*(uint8*)(link + 4)) & 31) - 1) & 0xFF;
 *     if (ab7c(ns)) tail 0x13C4E();
 *
 *   0xABF2(): return (uint8)[0x2000BEE0];                 // the 0xABC4 gate byte
 *   0xABFC(): return ([0x2000C268] >> 8) & 1;             // bit 8 of a status halfword
 */
#include <stdint.h>

extern uint8_t  g_bee0;        /* [0x2000BEE0] */
extern uint8_t  g_bee8;        /* [0x2000BEE8] connection-state byte */
extern uint16_t g_statusC268;  /* [0x2000C268] */

extern uint32_t query_8202(void);
extern void     dispatch_167a6(uint32_t code);
extern void     followup_13c4e(void);

uint32_t conn_state_transition_ab7c(uint32_t new_state) {
    uint8_t cur = g_bee8;
    if (cur == (uint8_t)new_state) return 0;
    if (query_8202()) {
        dispatch_167a6((new_state < cur) ? 150u : 151u);
    }
    g_bee8 = (uint8_t)new_state;
    return 1;
}

void conn_state_from_link_abc4(const uint8_t *link) {
    if (g_bee0 != 0u) return;
    uint32_t ns = (uint32_t)(uint8_t)(((link[4] & 31u) - 1u) & 0xFFu);
    if (conn_state_transition_ab7c(ns)) {
        followup_13c4e();
    }
}

uint32_t get_bee0_abf2(void) { return g_bee0; }

uint32_t get_status_bit8_abfc(void) {
    return (g_statusC268 >> 8) & 1u;
}
