/* Readable C for original v4.1.60 functions 0xA02E and 0xA04A (image base 0x8000).
 * A self-rearming 5-second timer built on the deferred-flag dispatch 0x9FB2 and the scheduler
 * 0x9124. Offline structural description only.
 *
 *   0xA02E(): gp[174] = 1; tail scheduler_add_9124(&deferred_dispatch_9fb2, 0, 5000, 0);
 *   0xA04A(): if (gp[174] != 0) tail 0xA02E();   // keep re-arming while the flag is set
 *             else return;
 */
#include <stdint.h>

extern uint8_t g_flag174;   /* gp[174] */
extern void    deferred_dispatch_9fb2(void);   /* 0x9FB2 */
extern void    scheduler_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, uint32_t ctx);

void arm_timer_a02e(void) {
    g_flag174 = 1;
    scheduler_add_9124(&deferred_dispatch_9fb2, 0, 5000, 0);   /* tail */
}

void rearm_if_set_a04a(void) {
    if (g_flag174 != 0) {
        arm_timer_a02e();     /* tail */
    }
}
