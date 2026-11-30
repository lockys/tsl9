/* Readable C for original v4.1.60 field-clear adapters 0xF750 / 0xF796 (image base 0x8000).
 * Two members of the characteristic-field follow-up family with identical structure (differing only
 * in which state byte they write): record the new value into the field state byte, rebuild the
 * packet (0xF1C2 over the state block 0x2000C1D0), and, if the notify flag is set, re-notify via
 * 0x9792. Offline structural description only.
 *
 *   0xF750(v, notify): [0x2000BF9C] = v; f1c2(0x2000C1D0, 1); if (notify) tail sub_9792(v);
 *   0xF796(v, notify): [0x2000BF9B] = v; f1c2(0x2000C1D0, 1); if (notify) tail sub_9792(v);
 */
#include <stdint.h>

#define STATE_BLOCK ((void *)0x2000C1D0u)

extern uint8_t g_bf9c, g_bf9b;

typedef struct {
    void (*packet_build_f1c2)(void *blk, uint32_t one);   /* 0xF1C2 */
    void (*sub_9792)(uint32_t v);                         /* 0x9792 */
} adapter_env_t;

void field_clear_f750(const adapter_env_t *e, uint32_t v, uint32_t notify) {
    g_bf9c = (uint8_t)v;
    e->packet_build_f1c2(STATE_BLOCK, 1);
    if (notify != 0u) {
        e->sub_9792(v);   /* tail */
    }
}

void field_clear_f796(const adapter_env_t *e, uint32_t v, uint32_t notify) {
    g_bf9b = (uint8_t)v;
    e->packet_build_f1c2(STATE_BLOCK, 1);
    if (notify != 0u) {
        e->sub_9792(v);   /* tail */
    }
}
