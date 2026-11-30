/* Readable C for original v4.1.60 function at 0xEEE0..0xEF6A (image base 0x8000).
 * The dual-pulse notification pump (the variant launched by 0xF016). When invoked to run (a0 == 0)
 * it sends one notification, schedules a trailing one-shot send, decrements the repeat counter and
 * reschedules itself; when invoked to stop (a0 != 0) it clears the active flag. Offline structural
 * description only. gp-free RAM globals: BF8C seq bit, BF8D select, BF8E repeat counter, BF11 active.
 *
 *   0xEEE0(a0):
 *     if (a0 != 0) { *active2_ptr_bd46() = 0; return; }   // stop
 *     [0x2000BF8C] = 0;
 *     send_edf2();
 *     s0 = [0x2000BF8D] ? 11 : 50;
 *     scheduler_add_9124(&send_edf2, 0, s0, 0);           // trailing one-shot send
 *     c = ([0x2000BF8E] - 1) & 0xFF;  [0x2000BF8E] = c;
 *     if (c != 0) tail scheduler_add_9124(&self, 0, [0x2000BF8D] ? 100 : 200, 0);
 *     else        tail scheduler_add_9124(&self, 0, s0, 1);   // last pulse: ctx = 1
 */
#include <stdint.h>

extern uint8_t g_seqBF8C;    /* [0x2000BF8C] */
extern uint8_t g_selBF8D;    /* [0x2000BF8D] */
extern uint8_t g_cntBF8E;    /* [0x2000BF8E] */
extern void    notify_send_edf2(void);   /* 0xEDF2 */
extern void    dual_pulse_pump_eee0_cb(void);  /* 0xEEE0 as a scheduler callback (ctx -> a0) */

typedef struct {
    uint8_t *(*active2_ptr_bd46)(void);            /* 0xBD46 -> &[0x2000BF11] */
    void     (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} dpp_env_t;

void dual_pulse_pump_eee0(const dpp_env_t *e, uint32_t a0) {
    if (a0 != 0) {
        *e->active2_ptr_bd46() = 0;      /* stop: clear active flag */
        return;
    }
    g_seqBF8C = 0;
    notify_send_edf2();

    uint32_t s0 = g_selBF8D ? 11u : 50u;
    e->scheduler_add_9124(&notify_send_edf2, 0, s0, 0);   /* trailing one-shot send */

    uint8_t c = (uint8_t)(g_cntBF8E - 1);
    g_cntBF8E = c;
    if (c != 0) {
        e->scheduler_add_9124(&dual_pulse_pump_eee0_cb, 0, g_selBF8D ? 100u : 200u, 0);
    } else {
        e->scheduler_add_9124(&dual_pulse_pump_eee0_cb, 0, s0, 1);   /* last pulse */
    }
}
