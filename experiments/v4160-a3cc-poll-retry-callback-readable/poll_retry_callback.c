/* Readable C for original v4.1.60 function 0xA3CC (image base 0x8000).
 * Offline structural description only.
 *
 * Self-rescheduling poll/retry callback. This is the timer callback armed/cancelled by the
 * 0xA664/0xA6AA guard pair (and by 0xAC0A). Each tick it samples two measurements, consults
 * the connection gate/sub-state, and either triggers the connection-mode action (0xAC0A) or
 * bumps a retry counter, rescheduling itself up to 30 ticks before giving up.
 *
 *   0x10402() : primary measurement
 *   0x10556() : secondary measurement
 *   0xABF2()  : gate getter  = [0x2000BEE0]
 *   0xAB5E()  : state getter  = [0x2000BEE9]
 *   0xA38E()  : retry-decision predicate
 *   0xAC0A(1) : connection-mode action (tail)
 *   0x9124 / 0x90B0 : scheduler add / cancel (tail), callback = self (0xA3CC)
 *   [0x2000BED1] : guard flag   [0x2000BED2] : retry counter
 *
 *   0xA3CC():
 *     ok = 0;
 *     if (meas_10402() > 34) ok = (meas_10556() < 61);
 *     if (gate_abf2() == 0 || state_ab5e() == 2) {           // eligible window
 *         if (ok) {
 *             [0x2000BED1] = 1;
 *             if (retry_a38e()) { tail AC0A(1); }            // launch action
 *             return;                                        // else drop out
 *         }
 *     }
 *     // bump retry counter
 *     c = ([0x2000BED2] + 1) & 0xFF;
 *     [0x2000BED2] = c;
 *     if (c <= 29) {
 *         tail sched_add_9124(&0xA3CC, 0, 1000, 0);          // retry in 1000 ticks
 *     } else {
 *         [0x2000BED2] = 0;                                  // give up: reset + latch guard
 *         [0x2000BED1] = 1;
 *         tail sched_cancel_90b0(&0xA3CC);
 *     }
 */
#include <stdint.h>

extern uint8_t g_bee0;   /* gate  [0x2000BEE0] */
extern uint8_t g_bee9;   /* state [0x2000BEE9] */
extern uint8_t g_bed1;   /* guard flag   [0x2000BED1] */
extern uint8_t g_bed2;   /* retry counter [0x2000BED2] */

extern uint32_t meas_10402(void);
extern uint32_t meas_10556(void);
extern uint32_t gate_abf2(void);
extern uint32_t state_ab5e(void);
extern uint32_t retry_a38e(void);
extern void     conn_mode_ac0a(uint32_t mode);
extern void     sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void     sched_cancel_90b0(void (*cb)(void));

void poll_retry_a3cc(void);   /* forward: self is the timer callback */

void poll_retry_a3cc(void) {
    uint32_t ok = 0;
    if (meas_10402() > 34u) {
        ok = (meas_10556() < 61u) ? 1u : 0u;
    }
    if (gate_abf2() == 0u || state_ab5e() == 2u) {
        if (ok) {
            g_bed1 = 1u;
            if (retry_a38e()) {
                conn_mode_ac0a(1);
            }
            return;
        }
    }
    uint32_t c = (uint32_t)(uint8_t)(g_bed2 + 1u);
    g_bed2 = (uint8_t)c;
    if (c <= 29u) {
        sched_add_9124(&poll_retry_a3cc, 0u, 1000u, 0);
    } else {
        g_bed2 = 0u;
        g_bed1 = 1u;
        sched_cancel_90b0(&poll_retry_a3cc);
    }
}
