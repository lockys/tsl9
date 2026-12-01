/* Readable C for original v4.1.60 functions 0x81B0, 0x81CA, 0x81DE, 0x820C, 0x821E and 0x828C
 * (image base 0x8000). Offline structural description only.
 *
 * Helpers around the connection-interval reading (via provider slot +124) and the gp+192
 * configuration-slot array (indices 0..2, one status byte each at gp+193+idx).
 *
 *   provider[+124]() : raw interval ticks, 0xD052 (not used here)
 *   conn = *(void**)(gp+84)
 *
 *   0x81B0(): return (provider_interval() * 10) >> 4;    // ticks -> units
 *   0x81CA(): return 0x81B0() * 1000;                    // -> micro-scaled
 *   0x81DE(): return (conn[5] & 3) + 1;                  // 1..4
 *   0x820C(idx): if (idx <= 2) [gp+193+idx] = 0;         // clear a config slot
 *   0x821E(idx): if (conn[4] & 8) return 0;              // predicate: slot usable
 *                if (idx > 2) return 0;
 *                return ([gp+193+idx] < 3);
 *   0x828C(): return ([0x2000BFB4] >= 4);                // threshold predicate
 */
#include <stdint.h>

typedef uint32_t (*provfn0)(void);
#define PROV_SLOT124 (*(provfn0 *)0x4007Cu)   /* 0x40000 + 124 */

extern uint8_t *g_conn;       /* *(uint8_t**)(gp+84) */
extern uint8_t  g_cfg[3];     /* [gp+193 .. gp+195] (slot status bytes) */
extern uint8_t  g_bfb4;       /* [0x2000BFB4] */

uint32_t interval_units_81b0(void) {
    return (PROV_SLOT124() * 10u) >> 4;
}

uint32_t interval_scaled_81ca(void) {
    return interval_units_81b0() * 1000u;
}

uint32_t conn_phy_81de(void) {
    return (g_conn[5] & 3u) + 1u;
}

void cfg_slot_clear_820c(uint32_t idx) {
    if (idx <= 2u) {
        g_cfg[idx] = 0;
    }
}

uint32_t cfg_slot_usable_821e(uint32_t idx) {
    if (g_conn[4] & 8u) return 0;
    if (idx > 2u) return 0;
    return g_cfg[idx] < 3u;
}

uint32_t threshold_ge4_828c(void) {
    return g_bfb4 >= 4u;
}
