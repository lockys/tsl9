/* Readable C for original v4.1.60 0x16B0A..0x16B4C (image base 0x8000): queries 0x16994(which, 44) and, by the low
 * two bits of its result, emits sub-actions via 0x16A7C, then tail-calls 0x16A30(which, 44, 0):
 *   if (r & 1) 0x16A7C(which, 97);
 *   if (r & 2) 0x16A7C(which, 113);
 *   return 0x16A30(which, 44, 0);
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*q_16994)(uint32_t which, uint32_t a1);          /* 0x16994 */
    void (*act_16a7c)(uint32_t which, uint32_t code);          /* 0x16A7C */
    void (*fin_16a30)(uint32_t which, uint32_t a1, uint32_t a2);/* 0x16A30 (tail) */
} ad_env_t;

void action_dispatch_16b0a(const ad_env_t *e, uint32_t which) {
    uint32_t r = e->q_16994(which, 44);
    if (r & 1)
        e->act_16a7c(which, 97);
    if (r & 2)
        e->act_16a7c(which, 113);
    e->fin_16a30(which, 44, 0);
}
