/* Readable C for original v4.1.60 function 0xAC0A (image base 0x8000).
 * Offline structural description only.
 *
 * Connection-mode handler. A global enable byte at gp+354 (0x20004162) selects between two
 * regimes:
 *   - disabled (gate == 0): forward an initial state to the dispatcher 0xD05C;
 *   - enabled  (gate != 0): if the live state already matches, latch command 13 and, for the
 *     "on" mode with a status bit set, arm a 300-tick timer whose callback is 0xAB02.
 *
 *   0x8202() : live state-query predicate
 *   0xB6F4(code) : command latch
 *   0xD05C(a0, a1, a2) : state dispatcher (tail)
 *   0x9124(cb, flag, delay, ctx) : scheduler add (tail)
 *   bit = ([0x2000C268] >> 8) & 1 : a status-halfword flag
 *
 *   0xAC0A(mode):
 *     gate = [gp+354];
 *     bit  = ([0x2000C268] >> 8) & 1;
 *     if (gate == 0) {
 *         if (mode == 0)      tail D05C(1, 1, 0);
 *         else if (bit == 0)  tail D05C(3, 1, 0);
 *         else                tail D05C(3, 2, 0);
 *     } else {
 *         if (query_8202() == mode) return;
 *         latch_b6f4(13);
 *         if (mode == 0) return;
 *         if (bit == 0)  return;
 *         tail sched_add_9124(&0xAB02, 0, 300, 0);
 *     }
 */
#include <stdint.h>

extern uint8_t  g_gate162;     /* [gp+354] = [0x20004162] */
extern uint16_t g_statusC268;  /* [0x2000C268] */
extern uint32_t query_8202(void);
extern void     latch_b6f4(uint32_t code);
extern void     dispatch_d05c(uint32_t a0, uint32_t a1, uint32_t a2);
extern void     sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void     timer_cb_ab02(void);

void conn_mode_ac0a(uint32_t mode) {
    uint32_t bit = (g_statusC268 >> 8) & 1u;
    if (g_gate162 == 0u) {
        if (mode == 0u)      dispatch_d05c(1, 1, 0);
        else if (bit == 0u)  dispatch_d05c(3, 1, 0);
        else                 dispatch_d05c(3, 2, 0);
        return;
    }
    if (query_8202() == mode) return;
    latch_b6f4(13);
    if (mode == 0u) return;
    if (bit == 0u) return;
    sched_add_9124(&timer_cb_ab02, 0u, 300u, 0);
}
