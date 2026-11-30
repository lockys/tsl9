/* Readable C for original v4.1.60 function at 0xF058..0xF0AE (image base 0x8000).
 * A simple notification-pulse toggle that schedules/cancels the one-shot send 0xEDF2 directly.
 * Start (a0 != 0) schedules a periodic send whose interval depends on the connection role
 * (conn[3] >> 6); stop (a0 == 0) cancels the scheduled send, forces the sequence bit, and sends a
 * final notification. Offline structural description only. conn = *(uint8_t**)(gp+84).
 *
 *   0xF058(a0):
 *     if (a0 != 0) {
 *         hi = conn[3] >> 6;
 *         delay = (hi == 1) ? 25 : (hi == 3) ? 40 : 32;
 *         tail scheduler_add_9124(&send_edf2, 1, delay, 0);
 *     } else {
 *         timer_cancel_90b0(&send_edf2);
 *         [0x2000BF8C] = 1;
 *         tail send_edf2();
 *     }
 */
#include <stdint.h>

extern uint8_t  g_seqBF8C;   /* [0x2000BF8C] */
extern uint8_t *g_conn;      /* *(uint8_t**)(gp+84) */
extern void     notify_send_edf2(void);   /* 0xEDF2 */

typedef struct {
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
    void (*timer_cancel_90b0)(void (*cb)(void));
} toggle_env_t;

void pulse_toggle_f058(const toggle_env_t *e, uint32_t a0) {
    if (a0 != 0) {
        uint8_t hi = (uint8_t)(g_conn[3] >> 6);
        uint32_t delay = (hi == 1u) ? 25u : (hi == 3u) ? 40u : 32u;
        e->scheduler_add_9124(&notify_send_edf2, 1, delay, 0);   /* tail */
    } else {
        e->timer_cancel_90b0(&notify_send_edf2);
        g_seqBF8C = 1;
        notify_send_edf2();                                      /* tail */
    }
}
