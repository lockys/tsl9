/* Readable C for original v4.1.60 functions 0xA9DE and 0xA9E8 (image base 0x8000).
 * Offline structural description only.
 *
 *   0xA9DE(): return (uint8)[0x2000BEDC];       // a state-byte getter (used by the polls)
 *   0xA9E8(): classify a 2x2-bit status word at 0x2000C272:
 *     lo = (hw >> 4) & 3;  hi = (hw >> 12) & 3;
 *     if (lo == 1) return 1;   if (hi == 1) return 1;     // state 1 takes priority
 *     if (lo == 2) return 2;   if (hi == 2) return 2;
 *     return 0;
 */
#include <stdint.h>

extern uint8_t  g_bedc;    /* [0x2000BEDC] */
extern uint16_t g_statusC272;   /* [0x2000C272] */

uint32_t get_bedc_a9de(void) { return g_bedc; }

uint32_t status_classify_a9e8(void) {
    uint16_t hw = g_statusC272;
    uint32_t lo = (hw >> 4) & 3u;
    uint32_t hi = (hw >> 12) & 3u;
    if (lo == 1u) return 1;
    if (hi == 1u) return 1;
    if (lo == 2u) return 2;
    if (hi == 2u) return 2;
    return 0;
}
