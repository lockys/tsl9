/* Readable C for original v4.1.60 function at 0x8180..0x81A8 (image base 0x8000).
 * The firmware main super-loop: it runs forever, each pass invoking the RAM-resident main handler
 * at [0x20000000], the scheduler/pump 0x17002, and the deferred-work/ISR drain 0x12C58, then kicking
 * the watchdog by writing 0xAAAA to [0x40003000]. Offline structural description only.
 *
 *   0x8180():
 *     for (;;) {
 *         (*(void(**)(void))0x20000000)();   // resident main handler
 *         sub_17002();                        // pump
 *         sub_12c58();                        // deferred-work / ISR drain
 *         *(volatile uint32_t*)0x40003000 = 0xAAAA;   // watchdog reload
 *     }
 */
#include <stdint.h>

#define RESIDENT_MAIN (*(void (**)(void))0x20000000u)
#define WATCHDOG      ((volatile uint32_t *)0x40003000u)
#define WDG_KICK      0xAAAAu

extern void sub_17002(void);
extern void sub_12c58(void);

void main_superloop_8180(void) {
    for (;;) {
        RESIDENT_MAIN();
        sub_17002();
        sub_12c58();
        *WATCHDOG = WDG_KICK;
    }
}
