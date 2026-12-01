/* Readable C for original v4.1.60 function 0xA4EE (image base 0x8000).
 * Offline structural description only.
 *
 * Connection-state orchestrator. Driven by a code (1 or 2) and the live query/guard/retry
 * predicates, it advances the state byte [0x2000BED1] and arms/cancels three timer callbacks
 * that were reconstructed separately:
 *   0xA3CC : self-rescheduling poll/retry callback
 *   0xA4CC : code classifier wrapper (flag 0)
 *   0xA4D8 : code classifier wrapper (flag 1)
 *
 * RAM:  [0x2000BED0] stage gate   [0x2000BED1] state   [0x2000BED2] counter
 *       [0x2000BED3] code snapshot
 * conn = *(void**)(gp+84); conn[4] link bits, conn[6] interval field.
 * gp bytes: [gp+353] enable, [gp+357] slot.
 *
 *   0x8202() query, 0x8440() guard, 0xA38E() retry-decision,
 *   0x9124(cb,flag,delay,ctx) scheduler add (tail), 0x90B0(cb) scheduler cancel.
 *
 *   0xA4EE(code):
 *     if ((code - 1) & 0xFF) > 1) {                  // code not in {1,2}
 *         if ([BED1] != 2) return;
 *         if (!retry_a38e()) { [BED1] = 1; return; }
 *         [BED1] = 3; [BED2] = 0;
 *         delay = (((conn[6] >> 1) & 7) * 1000) + 100;
 *         tail sched_add(&0xA3CC, 0, delay, 0);
 *     }
 *     if (!query_8202()) {
 *         if ([BED1] != 3) return;
 *         [BED1] = 2;
 *         tail sched_cancel(&0xA3CC);
 *     }
 *     f = conn[4];
 *     if ([BED0] == 0) {
 *         if ((f & 38) != 32) return;
 *         if ([gp+353] == 0) return;
 *         if (!guard_8440()) return;
 *         [BED3] = code; tail sched_add(&0xA4D8, 0, 500, 0);
 *     }
 *     [BED0] = 0;
 *     if (f & 32) {
 *         if (f & 6) return;
 *         if ([gp+353] == 0) return;         // -> schedule A4CC without touching state
 *     } else {
 *         if ((f & 6) == 0) return;
 *         if ([BED1] == 0) return;
 *         if ([gp+353] != 0) return;
 *         [BED1] = 2; sched_cancel(&0xA3CC);
 *     }
 *     if (((([gp+357]) - 1) & 0xFF) > 3) return;
 *     [BED3] = code; tail sched_add(&0xA4CC, 0, 500, 0);
 */
#include <stdint.h>

extern uint8_t *g_conn;        /* *(uint8_t**)(gp+84) */
extern uint8_t  g_bed0, g_bed1, g_bed2, g_bed3;  /* [0x2000BED0..BED3] */
extern uint8_t  g_gp353;       /* [gp+353] */
extern uint8_t  g_gp357;       /* [gp+357] */

extern uint32_t query_8202(void);
extern uint32_t guard_8440(void);
extern uint32_t retry_a38e(void);
extern void     sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void     sched_cancel_90b0(void (*cb)(void));
extern void     cb_a3cc(void);
extern void     cb_a4cc(void);
extern void     cb_a4d8(void);

void conn_state_orch_a4ee(uint32_t code) {
    if (((code - 1u) & 0xFFu) > 1u) {              /* code not in {1,2} */
        if (g_bed1 != 2u) return;
        if (!retry_a38e()) { g_bed1 = 1u; return; }
        g_bed1 = 3u;
        g_bed2 = 0u;
        {
            uint32_t delay = (((g_conn[6] >> 1) & 7u) * 1000u) + 100u;
            sched_add_9124(&cb_a3cc, 0u, delay, 0);
        }
        return;
    }

    if (!query_8202()) {
        if (g_bed1 != 3u) return;
        g_bed1 = 2u;
        sched_cancel_90b0(&cb_a3cc);               /* tail */
        return;
    }

    uint8_t f = g_conn[4];
    if (g_bed0 == 0u) {
        if ((f & 38u) != 32u) return;
        if (g_gp353 == 0u) return;
        if (!guard_8440()) return;
        g_bed3 = (uint8_t)code;
        sched_add_9124(&cb_a4d8, 0u, 500u, 0);
        return;
    }

    g_bed0 = 0u;
    if (f & 32u) {
        if (f & 6u) return;
        if (g_gp353 == 0u) return;
        /* fall to A4CC scheduling without changing state */
    } else {
        if ((f & 6u) == 0u) return;
        if (g_bed1 == 0u) return;
        if (g_gp353 != 0u) return;
        g_bed1 = 2u;
        sched_cancel_90b0(&cb_a3cc);               /* call, then continue */
    }

    if ((((uint32_t)g_gp357 - 1u) & 0xFFu) > 3u) return;
    g_bed3 = (uint8_t)code;
    sched_add_9124(&cb_a4cc, 0u, 500u, 0);
}
