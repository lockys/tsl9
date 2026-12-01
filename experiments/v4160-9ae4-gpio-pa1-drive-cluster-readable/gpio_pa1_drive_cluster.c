/* Readable C for original v4.1.60 functions 0x9AE4, 0x9AF0, 0x9B02 and 0x9B36
 * (image base 0x8000). Offline structural description only.
 *
 * A GPIOA PA1 output-drive cluster (STM32F1-style GPIO at 0x40010800: ODR +0x0C, BSRR +0x10,
 * BRR +0x14), gated by the software flag [gp+168]. Writing BSRR bit1 sets PA1; BRR bit1 clears
 * it; toggling ODR bit1 flips it. The flag [gp+168] holds the latched drive state.
 *
 *   0x9AE4(): BRR  = 2;                               // clear PA1
 *   0x9AF0(): if ([gp+168] == 0) BSRR = 2;            // set PA1 when not latched
 *   0x9B02(on): sched_cancel_90b0(&0x9AD2);           // drop the pending toggle timer
 *               [gp+168] = on;
 *               if (on) BRR = 2;                       // latched -> clear PA1
 *               else    0x9AF0();                      // released -> set PA1
 *   0x9B36(): if ([gp+168] == 0) ODR ^= 2;            // toggle PA1 when not latched
 */
#include <stdint.h>

#define GPIOA_ODR  (*(volatile uint32_t *)0x4001080Cu)
#define GPIOA_BSRR (*(volatile uint32_t *)0x40010810u)
#define GPIOA_BRR  (*(volatile uint32_t *)0x40010814u)

extern uint8_t g_gp168;                 /* [gp+168] drive-latch flag */
extern void    sched_cancel_90b0(void (*cb)(void));
extern void    cb_9ad2(void);           /* 0x9AD2 toggle-timer callback */

void pa1_clear_9ae4(void) {
    GPIOA_BRR = 2u;
}

void pa1_set_9af0(void) {
    if (g_gp168 == 0u) {
        GPIOA_BSRR = 2u;
    }
}

void pa1_latch_9b02(uint32_t on) {
    sched_cancel_90b0(&cb_9ad2);
    g_gp168 = (uint8_t)on;
    if (on != 0u) {
        GPIOA_BRR = 2u;
    } else {
        pa1_set_9af0();
    }
}

void pa1_toggle_9b36(void) {
    if (g_gp168 == 0u) {
        GPIOA_ODR ^= 2u;
    }
}
