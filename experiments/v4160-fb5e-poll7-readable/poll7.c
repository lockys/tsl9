/* Readable C for original v4.1.60 function at 0xFB5E..0xFBA0 (image base 0x8000).
 * The complement of the 0xFB1E poll: it keeps running (re-scheduling itself every 1500 units) while
 * the queried state is 7, marking gp[288] = 2; once the state is no longer 7 it clears gp[288] and
 * cancels the companion poll 0xFB1E. Offline structural description only.
 *
 *   0xFB5E():
 *     r = sub_a9de();
 *     if (r == 7) { gp[288] = 2; gp[291] = 0; tail scheduler_add_9124(&poll7_fb5e, 0, 1500, 0); }
 *     else        { gp[288] = 0; tail timer_cancel_90b0(&poll_fb1e); }
 */
#include <stdint.h>

extern uint8_t g_gp288, g_gp291;
extern void    poll7_fb5e_cb(void);   /* 0xFB5E self */
extern void    poll_fb1e(void);       /* 0xFB1E companion */

typedef struct {
    uint32_t (*sub_a9de)(void);                      /* 0xA9DE */
    void (*timer_cancel_90b0)(void (*cb)(void));     /* 0x90B0 */
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} poll7_env_t;

void poll7_fb5e(const poll7_env_t *e) {
    uint32_t r = e->sub_a9de();
    if (r == 7u) {
        g_gp288 = 2;
        g_gp291 = 0;
        e->scheduler_add_9124(&poll7_fb5e_cb, 0, 1500, 0);   /* tail: re-poll */
    } else {
        g_gp288 = 0;
        e->timer_cancel_90b0(&poll_fb1e);                    /* tail */
    }
}
