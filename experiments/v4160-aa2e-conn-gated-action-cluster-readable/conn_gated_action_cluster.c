/* Readable C for original v4.1.60 functions 0xAA2E, 0xAA60 and 0xAAA0 (image base 0x8000).
 * Offline structural description only.
 *
 * A symmetric connection-gated action family. All three gate on the active connection:
 *   conn = *(void**)(gp + 84);   proceed only if (conn != 0 && (conn[4] & 0x10)).
 * The 0x10 bit of conn[4] marks the connection as being in the eligible link state.
 *
 *   0x8202() : state-query predicate      -> nonzero when the action is currently applicable
 *   0x8440() : guard predicate            -> nonzero when the action must be held off
 *   0x9124(cb, flag, delay, ctx) : scheduler add (arm a timer callback)
 *   0x90B0(cb)                   : scheduler cancel (disarm a timer callback)
 *   0x17344(a0, a1)              : tail dispatch of the resulting state transition
 *
 * 0xAA2E is also the timer callback that 0xAA60 arms and 0xAAA0 cancels, so the three
 * form an arm / fire / cancel trio around the same 1000-tick timer.
 */
#include <stdint.h>

extern uint8_t *g_conn;                 /* *(uint8_t**)(gp + 84) */
extern uint32_t query_8202(void);
extern uint32_t guard_8440(void);
extern void     sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void     sched_cancel_90b0(void (*cb)(void));
extern void     dispatch_17344(uint32_t a0, uint32_t a1);

static int conn_eligible(void) {
    return g_conn != 0 && (g_conn[4] & 0x10u) != 0u;
}

void action_aa2e(void);   /* forward: used as the timer callback */

/* 0xAA2E: fire the transition if applicable and not held off. */
void action_aa2e(void) {
    if (!conn_eligible()) return;
    if (!query_8202()) return;          /* beqz a0,0xaa58 */
    if (guard_8440()) return;           /* bnez a0,0xaa58 */
    dispatch_17344(1, 0);               /* tail j 0x17344 */
}

/* 0xAA60: arm the 1000-tick timer for action_aa2e, then dispatch. */
void action_aa60(void) {
    if (!conn_eligible()) return;
    if (guard_8440()) return;           /* bnez a0,0xaa98 */
    sched_add_9124(&action_aa2e, 1u, 1000u, 0);
    dispatch_17344(1, 0);               /* tail j 0x17344 */
}

/* 0xAAA0: cancel the timer for action_aa2e, then dispatch the cleared state. */
void action_aaa0(void) {
    if (!conn_eligible()) return;
    if (!guard_8440()) return;          /* beqz a0,0xaad0 */
    sched_cancel_90b0(&action_aa2e);
    dispatch_17344(0, 0);               /* tail j 0x17344 */
}
