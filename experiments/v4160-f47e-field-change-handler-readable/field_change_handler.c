/* Readable C for original v4.1.60 function at 0xF47E..0xF4CE (image base 0x8000).
 * The generic per-field change handler shared by the 0xF6xx characteristic-field family. It records
 * the new value into the state byte and, depending on whether the value became non-zero or zero,
 * either clears the pending flag and fires the field callback, or rebuilds the packet (0xF1C2) and
 * cancels the field timer. It optionally re-notifies via 0x9792 and always tail-calls the
 * deferred-work entry 0x13D48. Offline structural description only.
 *
 *   0xF47E(flagptr, stateptr, newval, notify, mode, cb):
 *     *stateptr = newval;
 *     if (newval != 0) { if (mode == 0) { *flagptr = 0; cb(0); } }
 *     else { packet_build_f1c2(&STATE_BLOCK, 1); if (mode == 0) timer_cancel_90b0(cb); }
 *     if (notify) sub_9792(newval);
 *     tail deferred_13d48(0);
 */
#include <stdint.h>

#define STATE_BLOCK ((void *)0x2000C1D0u)

typedef struct {
    void (*cb)(uint32_t);                      /* the per-field callback (a5) */
    void (*sub_9792)(uint32_t v);              /* 0x9792 */
    void (*timer_cancel_90b0)(void (*cb)(uint32_t)); /* 0x90B0 */
    void (*packet_build_f1c2)(void *blk, uint32_t one); /* 0xF1C2 */
    void (*deferred_13d48)(uint32_t z);        /* 0x13D48 */
} fch_env_t;

void field_change_handler_f47e(const fch_env_t *e, uint8_t *flagptr, uint8_t *stateptr,
                               uint32_t newval, uint32_t notify, uint32_t mode) {
    *stateptr = (uint8_t)newval;

    if (newval != 0u) {
        if (mode == 0u) {
            *flagptr = 0;
            e->cb(0);
        }
    } else {
        e->packet_build_f1c2(STATE_BLOCK, 1);
        if (mode == 0u) {
            e->timer_cancel_90b0(e->cb);
        }
    }

    if (notify != 0u) {
        e->sub_9792(newval);
    }
    e->deferred_13d48(0);   /* tail */
}
