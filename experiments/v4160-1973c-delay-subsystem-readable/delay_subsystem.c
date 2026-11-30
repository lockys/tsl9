/* Readable C for original v4.1.60 delay subsystem at 0x1973C / 0x19764 (image base 0x8000).
 * 0x1973C derives the per-microsecond cycle count from the system clock frequency (set by the clock
 * giant 0x1929A into gp[108]); 0x19764 uses it to busy-wait a microsecond delay on the hardware
 * timer at 0xE000F000. Offline structural description only.
 *
 *   0x1973C(): mhz = gp[108] / 8000000;            // 8,000,000 = 0x7A1200
 *              (uint8)gp[382] = mhz & 0xFF;        // cycles-per-microsecond
 *              (uint16)gp[380] = (mhz * 1000);     //   scaled x1000
 *
 *   0x19764(us): t = (timer @ 0xE000F000);
 *                t[4] &= ~1;                       // disable
 *                t[16] = gp[382] * us;             // reload = cycles-per-us * microseconds
 *                t[20] = 0;
 *                t[0] |= 0x10;                      // (prescale/mode bit)
 *                t[0] |= 0x21;                      // enable + one-shot
 *                while ((t[4] & 1) == 0) ;          // wait for the expiry flag
 *                t[0] &= ~1;                         // stop
 */
#include <stdint.h>

/* global scratch bank (gp-relative) */
extern uint8_t  g_cyc_per_us;     /* gp[382] */
extern uint16_t g_cyc_per_us_k;   /* gp[380] */
extern uint32_t g_sysclk;         /* gp[108] */

#define SYSCLK_UNIT 8000000u

typedef struct {
    volatile uint32_t CTRL;    /* +0  */
    volatile uint32_t STATUS;  /* +4  (bit0 = expiry flag, bit0 writable-0 to clear enable) */
    volatile uint32_t _r8;     /* +8  */
    volatile uint32_t _rC;     /* +12 */
    volatile uint32_t RELOAD;  /* +16 */
    volatile uint32_t AUX;     /* +20 */
} delay_timer_t;

#define DELAY_TIMER ((delay_timer_t *)0xE000F000u)

void delay_calibrate_1973c(void) {
    uint32_t mhz = g_sysclk / SYSCLK_UNIT;
    g_cyc_per_us   = (uint8_t)(mhz & 0xFFu);
    g_cyc_per_us_k = (uint16_t)(mhz * 1000u);
}

void delay_us_19764(uint32_t us) {
    delay_timer_t *t = DELAY_TIMER;
    t->STATUS &= ~1u;                       /* disable */
    t->RELOAD = (uint32_t)g_cyc_per_us * us;
    t->AUX = 0;
    t->CTRL |= 0x10u;
    t->CTRL |= 0x21u;                        /* enable + start */
    while ((t->STATUS & 1u) == 0u) {
        /* wait for the timer expiry flag */
    }
    t->CTRL &= ~1u;                          /* stop */
}
