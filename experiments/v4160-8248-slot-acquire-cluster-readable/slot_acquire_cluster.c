/* Readable C for original v4.1.60 slot-acquire guard 0x8248 and two state getters 0x828C / 0x829E
 * (image base 0x8000). Offline structural description only.
 *
 *   0x8248(value, lo, hi, slot, payload):   range-guarded one-shot slot acquire
 *     if (value < lo || value > hi) {        // out of range
 *         if (*slot) *slot = 0;              //   release a held slot
 *         return;
 *     }
 *     if (*slot) return;                      // already held -> nothing
 *     *slot = 1;                              // take the slot
 *     if (check_d052(...) == 4)               // gate on the helper's verdict
 *         tail dispatch_167a6(payload);       //   hand the payload on
 *     // else: slot stays held, return
 *
 *   0x828C() : return [0x2000BFB4] >= 4 ? 1 : 0;
 *   0x829E() : return (uint8)[0x2000BFB5];
 */
#include <stdint.h>

extern uint8_t  g_stateB4;   /* [0x2000BFB4] */
extern uint8_t  g_stateB5;   /* [0x2000BFB5] */

typedef struct {
    uint32_t (*check_d052)(uint32_t value, uint32_t lo, uint32_t hi, volatile uint8_t *slot);
    void     (*dispatch_167a6)(uint32_t payload);
} slot_env_t;

void slot_acquire_8248(const slot_env_t *e, uint32_t value, uint32_t lo, uint32_t hi,
                       volatile uint8_t *slot, uint32_t payload) {
    uint8_t held = *slot;
    if (value < lo || value > hi) {       /* out of range */
        if (held) {
            *slot = 0;                    /* release */
        }
        return;
    }
    if (held) {
        return;                           /* already held */
    }
    *slot = 1;                            /* acquire */
    if (e->check_d052(value, lo, hi, slot) == 4u) {
        e->dispatch_167a6(payload);       /* tail dispatch */
    }
}

uint32_t state_ge4_828c(void) {
    return (g_stateB4 >= 4u) ? 1u : 0u;
}

uint32_t state_byte_829e(void) {
    return g_stateB5;
}
