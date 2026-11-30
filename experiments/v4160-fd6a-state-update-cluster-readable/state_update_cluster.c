/* Readable C for original v4.1.60 functions 0xFD6A / 0xFDA0 / 0xFDF6 (image base 0x8000).
 * Small state helpers for the gp[288..291] notification block. Offline structural description only.
 *
 *   0xFD6A(a0): update gp[290].
 *     if (a0 != 3) gp[290] = a0;
 *     else if (gp[290] != 0) gp[290] = (gp[290] == 1) ? 2 : 1;      // toggle 1<->2
 *     else gp[290] = (([0x2000C257] & 3) == 1) ? 2 : 1;            // seed from the role nibble
 *   0xFDA0(): return (uint8)gp[289];
 *   0xFDF6(a0): gp[288] = (a0 == 0) ? 2 : 1; if (a0 == 0) gp[291] = 0;
 */
#include <stdint.h>

extern uint8_t g_gp288, g_gp289, g_gp290, g_gp291;
extern uint8_t g_c257;   /* [0x2000C257] */

void state_update_fd6a(uint32_t a0) {
    if (a0 != 3u) {
        g_gp290 = (uint8_t)a0;
    } else if (g_gp290 != 0u) {
        g_gp290 = (g_gp290 == 1u) ? 2u : 1u;
    } else {
        g_gp290 = ((g_c257 & 3u) == 1u) ? 2u : 1u;
    }
}

uint32_t get_gp289_fda0(void) { return g_gp289; }

void set_fdf6(uint32_t a0) {
    g_gp288 = (a0 == 0u) ? 2u : 1u;
    if (a0 == 0u) {
        g_gp291 = 0;
    }
}
