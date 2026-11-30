/* Readable C for original v4.1.60 functions 0xD662 / 0xD668 / 0xD68A (image base 0x8000).
 * A gp[240..241] state block getter, a 500-unit timer arm/disarm, and a 2-byte reset.
 * Offline structural description only.
 *
 *   0xD662(): return (uint8)gp[241];
 *   0xD668(a0): if (a0 != 0) tail scheduler_add_9124(&cb_d50a, 0, 500, 0);
 *               else         tail timer_cancel_90b0(&cb_d50a);
 *   0xD68A(): tail provider+72(&gp[240], 0, 2);
 */
#include <stdint.h>

extern uint8_t g_gp241;
extern void    cb_d50a(void);   /* 0xD50A */

typedef struct {
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
    void (*timer_cancel_90b0)(void (*cb)(void));
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} tt_env_t;

uint32_t get_gp241_d662(void) { return g_gp241; }

void timer_toggle_d668(const tt_env_t *e, uint32_t a0) {
    if (a0 != 0u) {
        e->scheduler_add_9124(&cb_d50a, 0, 500, 0);   /* tail */
    } else {
        e->timer_cancel_90b0(&cb_d50a);               /* tail */
    }
}

void zero_gp240_d68a(const tt_env_t *e, uint8_t *gp240) {
    e->fill_72(gp240, 0, 2);   /* tail */
}
