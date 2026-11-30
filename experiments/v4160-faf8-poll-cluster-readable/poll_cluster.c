/* Readable C for original v4.1.60 functions 0xFAF8 / 0xFAFE / 0xFB0C / 0xFB1E (image base 0x8000).
 * Accessors/reset for the gp[284..286] field block plus a self-rescheduling 1500-unit poll.
 * Offline structural description only.
 *
 *   0xFAF8(a0): gp[284] = a0;
 *   0xFAFE()  : gp[286] = gp[285];                       // snapshot current -> previous
 *   0xFB0C()  : tail provider+72(&gp[284], 0, 3);        // zero the 3-byte block
 *   0xFB1E()  : r = sub_a9de();
 *               if (r == 1 || r == 7) tail timer_cancel_90b0(&cb_fb5e);
 *               else { gp[288] = 1; tail scheduler_add_9124(&poll_fb1e, 0, 1500, 0); }
 */
#include <stdint.h>

extern uint8_t g_gp284, g_gp285, g_gp286, g_gp288;
extern void    poll_fb1e_cb(void);   /* 0xFB1E as a scheduler callback (self re-poll) */
extern void    cb_fb5e(void);        /* 0xFB5E */

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
    uint32_t (*sub_a9de)(void);                               /* 0xA9DE */
    void (*timer_cancel_90b0)(void (*cb)(void));              /* 0x90B0 */
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} poll_env_t;

void set_gp284_faf8(uint32_t a0) { g_gp284 = (uint8_t)a0; }

void snapshot_fafe(void) { g_gp286 = g_gp285; }

void zero_block_fb0c(const poll_env_t *e, uint8_t *gp284) {
    e->fill_72(gp284, 0, 3);   /* tail */
}

void poll_fb1e(const poll_env_t *e) {
    uint32_t r = e->sub_a9de();
    if (r == 1u || r == 7u) {
        e->timer_cancel_90b0(&cb_fb5e);   /* tail */
    } else {
        g_gp288 = 1;
        e->scheduler_add_9124(&poll_fb1e_cb, 0, 1500, 0);   /* tail: re-poll */
    }
}
