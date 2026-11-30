/* Readable C for original v4.1.60 small state accessors (image base 0x8000). These are the tiny getters/setters used
 * as boundaries throughout the firmware. Offline structural description only.
 *   0x8440()     : return gp[364];                         // connection "connected" flag
 *   0x81AA()     : return gp[167];
 *   0x820C(idx)  : if (idx <= 2) gp[193 + idx] = 0;        // clear a per-slot state byte
 *   0x821E(idx)  : if ((*(gp+84))[4] & 8) return 0;        // busy -> 0
 *                  if (idx > 2) return 0;
 *                  return gp[193 + idx] < 3;               // slot "ready" test
 *   0x828C()     : return [0x2000BFB4] >= 4;               // retry/attempt counter threshold
 *   0x829E()     : return [0x2000BFB5]; */
#include <stdint.h>

extern volatile uint8_t gp[];   /* GP-relative data; gp[364], gp[167], gp[193..195] */

uint32_t get_connected_8440(void) { return gp[364]; }

uint32_t get_gp167_81aa(void) { return gp[167]; }

void clear_slot_state_820c(uint32_t idx) {
    if (idx <= 2)
        gp[193 + idx] = 0;
}

uint32_t slot_ready_821e(const uint8_t *st, uint32_t idx) {   /* st = *(gp+84) */
    if (st[4] & 8u)
        return 0;
    if (idx > 2)
        return 0;
    return gp[193 + idx] < 3u;
}

uint32_t counter_ge4_828c(void) {
    return *(volatile uint8_t *)0x2000BFB4u >= 4u;
}

uint32_t get_bfb5_829e(void) {
    return *(volatile uint8_t *)0x2000BFB5u;
}
