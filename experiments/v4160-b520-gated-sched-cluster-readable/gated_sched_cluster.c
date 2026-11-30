/* Readable C for original v4.1.60 functions 0xB520 / 0xB572 / 0xB584 (image base 0x8000).
 * Offline structural description only. conn = *(uint8_t**)(gp+84).
 *
 *   0xB520(): gated 3-second scheduler.
 *     if ((conn[96] & 0xC0) == 0) return;
 *     if ((uint8)(gp[357] - 1) > 3) return;
 *     if (sub_f65c() != 0) return;
 *     if (sub_d3e8() != 0) return;
 *     tail scheduler_add_9124(&0xB29A, 0, 3000, 0);
 *
 *   0xB572(flag): [0x2000BEED] = flag ? 1 : 2;  tail sub_9792();
 *   0xB584(): return [0x2000BEED] == 1 ? 1 : 0;
 */
#include <stdint.h>

extern uint8_t  g_stBEED;   /* [0x2000BEED] */
extern uint8_t *g_conn;     /* *(uint8_t**)(gp+84) */
extern uint8_t  g_cfg357;   /* gp[357] */
extern void     maint_b29a(void);   /* 0xB29A (scheduled callback) */
extern void     sub_9792(void);     /* 0x9792 */

typedef struct {
    uint32_t (*sub_f65c)(void);     /* 0xF65C */
    uint32_t (*sub_d3e8)(void);     /* 0xD3E8 */
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} gated_env_t;

void gated_sched_b520(const gated_env_t *e) {
    if ((g_conn[96] & 0xC0u) == 0u) {
        return;
    }
    if ((uint8_t)(g_cfg357 - 1u) > 3u) {
        return;
    }
    if (e->sub_f65c() != 0u) {
        return;
    }
    if (e->sub_d3e8() != 0u) {
        return;
    }
    e->scheduler_add_9124(&maint_b29a, 0, 3000, 0);   /* tail */
}

void set_beed_b572(uint32_t flag) {
    g_stBEED = (uint8_t)(flag ? 1u : 2u);
    sub_9792();   /* tail */
}

uint32_t get_beed_b584(void) {
    return (g_stBEED == 1u) ? 1u : 0u;
}
