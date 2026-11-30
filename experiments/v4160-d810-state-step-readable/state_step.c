/* Readable C for original v4.1.60 function at 0xD810..0xD866 (image base 0x8000).
 * A one-shot state-machine step driven by the pending state byte at 0x2000BF80: it dispatches the
 * high states (24 -> notify 0xD7D4(0), 25 -> 0xF82C, 26 -> notify 0xD7D4(1)), latches the low states
 * 1..19 into 0x2000BF6E, and in all cases clears the pending state to 0. Offline structural only.
 *
 *   0xD810():
 *     s = [0x2000BF80];
 *     if (s == 24) sub_d7d4(0);
 *     else if (s == 25) sub_f82c();
 *     else if (s == 26) sub_d7d4(1);
 *     else if (s >= 1 && s <= 19) [0x2000BF6E] = s;
 *     [0x2000BF80] = 0;
 */
#include <stdint.h>

extern uint8_t g_pend;   /* [0x2000BF80] pending state */
extern uint8_t g_lat;    /* [0x2000BF6E] latched low state */

typedef struct {
    void (*sub_d7d4)(uint32_t a);   /* 0xD7D4 */
    void (*sub_f82c)(void);         /* 0xF82C */
} env_t;

void state_step_d810(const env_t *e) {
    uint8_t s = g_pend;
    if (s == 24u) {
        e->sub_d7d4(0);
    } else if (s == 25u) {
        e->sub_f82c();
    } else if (s == 26u) {
        e->sub_d7d4(1);
    } else if (s >= 1u && s <= 19u) {
        g_lat = s;
    }
    g_pend = 0;
}
