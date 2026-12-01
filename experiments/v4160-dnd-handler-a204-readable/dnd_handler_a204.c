/* Readable, named C for the complete DND (免打擾) handler at 0xA204 (v4.1.60).
 * Offline structural description only. Consolidates the separately-verified slices:
 *   - connection branch-class update  (experiments/v4160-dnd-conn-class-readable)
 *   - connection value sub-class update(experiments/v4160-dnd-value-subclass-readable)
 *   - pending-request selector         (experiments/v4160-dnd-request-select-readable)
 * and adds the gate head (0xA208) and the count/decrement path (0xA2A8).
 *
 * Named RAM fields (V4.1.60 gp offsets):
 *   g_dnd_gate    = [gp+172]  immediate-dispatch gate
 *   g_dnd_blocked = [gp+174]  base-class block flag
 *   g_dnd_value   = [gp+178]  DND toggle/parity flag
 *   g_dnd_count   = [gp+179]  repeat/debounce counter
 *   g_dnd_branch  = [gp+180]  request class
 *   conn = *(uint8_t**)(gp+84)
 *
 * Helpers: query_8202() live-state predicate; dispatch_d05c(a0,a1,a2) state dispatch (tail);
 * latch_b6ea(code) command latch (tail); provider_random_56() provider slot +56.
 *
 * These are the TSL9 module's internal DND states/codes, grounded in the firmware and the
 * project DND model. They are NOT decoded Tesla CAN-bus signals (no TSL9-specific Tesla CAN
 * spec exists).
 */
#include <stdint.h>

extern uint8_t *g_conn;
extern uint8_t  g_dnd_gate, g_dnd_blocked, g_dnd_value, g_dnd_count, g_dnd_branch;
extern uint32_t query_8202(void);
extern void     dispatch_d05c(uint32_t a0, uint32_t a1, uint32_t a2);
extern void     latch_b6ea(uint32_t code);
extern uint32_t provider_random_56(void);

static void dnd_select_and_latch(void) {        /* 0xA26E */
    uint32_t branch = g_dnd_branch, value = g_dnd_value, request;
    if (branch == 0u) {
        if (g_dnd_blocked) return;               /* base class blocked -> no request */
        request = value ? 3u : 1u;
    } else if (branch == 3u) {
        request = value ? 10u : 12u;
    } else {
        request = value ? 11u : 9u;
    }
    latch_b6ea(request);
}

void dnd_handler_a204(uint32_t raw) {
    if (g_dnd_gate != 0u) {                       /* 0xA208 immediate-dispatch gate */
        if (raw == 0u) return;
        if (!query_8202()) return;
        dispatch_d05c(3u, 1u, 0u);
        return;
    }
    if (raw == 0u) {                              /* 0xA2A8 decrement path */
        if (g_dnd_count == 0u) return;
        g_dnd_count = (uint8_t)(g_dnd_count - 1u);
        if (g_dnd_count != 0u) return;
        g_dnd_value = (uint8_t)(g_dnd_value == 0u);   /* toggle */
        dnd_select_and_latch();
        return;
    }
    if (g_dnd_count != 0u) return;                /* 0xA22C */
    g_dnd_count = (uint8_t)raw;                   /* [gp+179] = raw */

    uint32_t cls = (uint32_t)(g_conn[4] >> 6);    /* 0xA234 branch class */
    switch (cls) {
    case 0: g_dnd_branch = 0; break;
    case 1: g_dnd_branch = 1; break;
    case 2: g_dnd_branch = (uint8_t)(g_dnd_branch == 0u); break;  /* toggle */
    default: g_dnd_branch = 3; break;
    }

    uint32_t sub = (uint32_t)(g_conn[9] & 3u);    /* 0xA254 value sub-class */
    switch (sub) {
    case 0: g_dnd_value = 0; break;
    case 1: g_dnd_value = 1; break;
    case 2: break;                                /* unchanged */
    default: g_dnd_value = (uint8_t)(provider_random_56() & 1u); break;
    }

    dnd_select_and_latch();
}
