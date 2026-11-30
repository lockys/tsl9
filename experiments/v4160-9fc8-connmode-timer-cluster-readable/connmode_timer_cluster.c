/* Readable C for original v4.1.60 connection-mode timer/counter subsystem
 * 0x9FB2 / 0x9FC2 / 0x9FC8 / 0xA00C / 0xA024 (image base 0x8000). Offline structural description.
 *
 *   0x9FB2(): if (gp[174]) { gp[174] = 0; tail sub_17320(); }     // deferred-flag dispatch
 *   0x9FC2(): return gp[172];                                      // conn-mode flag getter
 *   0x9FC8(): gp[172] = 0;                                         // arm the conn-mode timer
 *             conn = *(void**)(gp+84);
 *             if ((conn[8] & 16) && status_8202() != 0 && gp[354] == 0)
 *                 tail scheduler_add_9124(&set_conn_mode_flag_9f7a, 0, 10000, 0);
 *   0xA00C(v): if (v > 24) { if (gp[173] == 0) tail 0x9FC8(); }    // threshold -> arm
 *             else         { if (gp[173] != 0) gp[173]--; }        // count down
 *   0xA024(): gp[173] = 25; tail set_conn_mode_flag_9f7a();        // reset counter
 */
#include <stdint.h>

extern uint8_t  g_flag172;   /* gp[172] */
extern uint8_t  g_cnt173;    /* gp[173] */
extern uint8_t  g_flag174;   /* gp[174] */
extern uint8_t  g_val354;    /* gp[354] */
extern uint8_t *g_conn;      /* *(uint8_t**)(gp+84) */

extern void     sub_17320(void);
extern uint32_t status_8202(void);
extern void     scheduler_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, uint32_t ctx);
extern void     set_conn_mode_flag_9f7a(void);   /* 0x9F7A */

void deferred_dispatch_9fb2(void) {
    if (g_flag174) {
        g_flag174 = 0;
        sub_17320();          /* tail */
    }
}

uint32_t get_conn_mode_flag_9fc2(void) {
    return g_flag172;
}

void arm_conn_mode_timer_9fc8(void) {
    g_flag172 = 0;
    if ((g_conn[8] & 16u) && status_8202() != 0u && g_val354 == 0u) {
        scheduler_add_9124(&set_conn_mode_flag_9f7a, 0, 10000, 0);   /* tail */
    }
}

void conn_mode_tick_a00c(uint32_t v) {
    if (v > 24u) {
        if (g_cnt173 == 0u) {
            arm_conn_mode_timer_9fc8();      /* tail */
        }
    } else {
        if (g_cnt173 != 0u) {
            g_cnt173--;
        }
    }
}

void conn_mode_reset_a024(void) {
    g_cnt173 = 25;
    set_conn_mode_flag_9f7a();               /* tail */
}
