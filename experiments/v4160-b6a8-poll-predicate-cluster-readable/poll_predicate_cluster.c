/* Readable C for original v4.1.60 functions 0xB6A8 and 0xB6BC (image base 0x8000).
 * Offline structural description only.
 *
 *   0xB6A8(): return ((uint8)[0x2000C234] & 0x30) == 0x20 ? 1 : 0;   // 2-bit field == 0b10
 *   0xB6BC(): r = 0xB6A8(); [0x2000BF01] = r;
 *             if (r != 0) tail scheduler_add_9124(&0xB6BC, 0, 100, 0);  // re-poll every 100 units
 *             // else return
 */
#include <stdint.h>

extern uint8_t g_stC234;   /* [0x2000C234] */
extern uint8_t g_pollBF01; /* [0x2000BF01] latched poll result */

extern void poll_predicate_b6bc(void);   /* self (for the re-schedule) */
extern void scheduler_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, uint32_t ctx);

uint32_t poll_predicate_test_b6a8(void) {
    return ((g_stC234 & 0x30u) == 0x20u) ? 1u : 0u;
}

void poll_predicate_b6bc(void) {
    uint32_t r = poll_predicate_test_b6a8();
    g_pollBF01 = (uint8_t)r;
    if (r != 0u) {
        scheduler_add_9124(&poll_predicate_b6bc, 0, 100, 0);   /* tail: re-poll */
    }
}
