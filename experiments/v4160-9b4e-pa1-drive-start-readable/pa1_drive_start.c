/* Readable C for original v4.1.60 function 0x9B4E (image base 0x8000).
 * Offline structural description only.
 *
 * "Start PA1 drive" entry. Completes the GPIOA PA1 cluster (0x9AE4/0x9AF0/0x9B02/0x9B36): it
 * releases the drive latch, optionally arms the 5000-tick toggle timer (callback 0x9AD2) when
 * the connection requests it, configures the GPIOA pin, and sets PA1.
 *
 *   conn = *(void**)(gp+84);
 *   0x9124(cb, flag, delay, ctx) : scheduler add
 *   0x9A24(base, a1, a2)         : GPIO pin configure
 *   0x9AF0()                     : set PA1 (tail)
 *
 *   0x9B4E():
 *     [gp+168] = 0;
 *     if (conn[3] & 16) sched_add_9124(&0x9AD2, 0, 5000, 0);
 *     gpio_cfg_9a24(0x40010800, 2, 16);
 *     tail 0x9AF0();
 */
#include <stdint.h>

extern uint8_t *g_conn;        /* *(uint8_t**)(gp+84) */
extern uint8_t  g_gp168;       /* [gp+168] drive-latch flag */
extern void sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void gpio_cfg_9a24(uint32_t base, uint32_t a1, uint32_t a2);
extern void pa1_set_9af0(void);
extern void cb_9ad2(void);     /* 0x9AD2 toggle-timer callback */

void pa1_drive_start_9b4e(void) {
    g_gp168 = 0u;
    if (g_conn[3] & 16u) {
        sched_add_9124(&cb_9ad2, 0u, 5000u, 0);
    }
    gpio_cfg_9a24(0x40010800u, 2u, 16u);
    pa1_set_9af0();
}
