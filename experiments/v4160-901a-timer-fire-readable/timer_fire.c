/* Readable C for original v4.1.60 function at 0x901A..0x9078 (image base 0x8000).
 * The timer-fire dispatcher over the 15-entry timer table at 0x2000BE08 (stride 12; the same table
 * the add 0x09124 / cancel 0x090B0 routines manage). Given a pending-timer bitmask, it fires the
 * lowest set bit's timer: auto-removing one-shot entries (flag == 0) before invoking the callback,
 * and returns the mask with that one bit cleared (callers loop until it returns 0). The first
 * argument is unused. Offline structural description only.
 *
 * Entry layout: { uint8 flag@0, void(*cb)(void*)@4, void *ctx@8 }.
 */
#include <stdint.h>
#include <stddef.h>

#define TIMER_TABLE ((uint8_t *)0x2000BE08u)
#define N_TIMERS 15

typedef struct {
    uint8_t  flag;      /* +0 : nonzero = periodic (keep), 0 = one-shot (auto-remove) */
    uint8_t  pad[3];
    void   (*cb)(void *ctx);  /* +4 */
    void    *ctx;             /* +8 */
} timer_entry_t;

uint32_t timer_fire_901a(uint32_t unused, uint32_t pending) {
    (void)unused;
    timer_entry_t *table = (timer_entry_t *)TIMER_TABLE;

    for (uint32_t i = 0; i < N_TIMERS; i++) {
        if (((pending >> i) & 1u) == 0u) {
            continue;
        }
        timer_entry_t *e = &table[i];
        void (*cb)(void *) = e->cb;
        if (cb != NULL) {
            void *ctx = e->ctx;
            if (e->flag == 0u) {           /* one-shot: remove before firing */
                e->cb = NULL;
                e->ctx = NULL;
            }
            cb(ctx);
        }
        return (uint16_t)(pending ^ (1u << i));
    }
    return 0;
}
