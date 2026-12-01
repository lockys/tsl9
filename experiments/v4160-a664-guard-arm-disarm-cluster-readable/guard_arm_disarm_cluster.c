/* Readable C for original v4.1.60 functions 0xA664 and 0xA6AA (image base 0x8000).
 * Offline structural description only.
 *
 * A symmetric guard-flag arm/disarm pair over the byte [0x2000BED1] (the same presence byte
 * returned by 0xA968). Both cancel the 0xA3CC scheduler timer and hand off to the deferred-work
 * entry 0x13D48(0). conn = *(void**)(gp+84); conn[4] carries link-state bits.
 *
 *   0xA664():  // arm: enter guarded state once
 *     f = conn[4];
 *     if ((f & 6) == 0) return;                   // link not in the required sub-state
 *     if (((f & 32) | [0x2000BED1]) != 0) return; // bit5 busy, or already armed
 *     [0x2000BED1] = 1;
 *     sched_cancel_90b0(&0xA3CC);
 *     tail 0x13D48(0);
 *
 *   0xA6AA():  // disarm: leave guarded state
 *     if ([0x2000BED1] == 0) return;              // not armed
 *     [0x2000BED1] = 0;
 *     sched_cancel_90b0(&0xA3CC);
 *     tail 0x13D48(0);
 */
#include <stdint.h>

extern uint8_t *g_conn;         /* *(uint8_t**)(gp+84) */
extern uint8_t  g_bed1;         /* [0x2000BED1] guard flag */
extern void     sched_cancel_90b0(void (*cb)(void));
extern void     deferred_13d48(uint32_t a0);
extern void     timer_cb_a3cc(void);

void guard_arm_a664(void) {
    uint8_t f = g_conn[4];
    if ((f & 6u) == 0u) return;
    if (((f & 32u) | g_bed1) != 0u) return;
    g_bed1 = 1u;
    sched_cancel_90b0(&timer_cb_a3cc);
    deferred_13d48(0);
}

void guard_disarm_a6aa(void) {
    if (g_bed1 == 0u) return;
    g_bed1 = 0u;
    sched_cancel_90b0(&timer_cb_a3cc);
    deferred_13d48(0);
}
