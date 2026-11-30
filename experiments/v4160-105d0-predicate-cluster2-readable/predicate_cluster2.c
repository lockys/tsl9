/* Readable C for original v4.1.60 0x105D0 / 0x105EC / 0x1061C (image base 0x8000): two more frame-descriptor
 * predicates and a self-rearming flag clearer. Offline structural description only.
 *   0x105D0(ptr) : return 1 iff ptr[7]==0 and the halfword ptr[8] is 0 and ptr[10]==0.
 *   0x105EC(ptr) : if ptr[4] > 14 return 0; else return 1 iff (ptr[5]&0xDF)==16 or ptr[5]==32 or ptr[5]==244.
 *   0x1061C()    : clear the flag byte [0x2000BFB8]; tail-call 0x90B0(&0x1061C) to re-arm this handler. */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)

typedef struct { void (*arm_90b0)(void *cb); void *self_1061c; } sc_env_t;

/* 0x105D0 */
uint32_t desc_is_empty_c_105d0(const uint8_t *ptr) {
    if (ptr[7] != 0)
        return 0;
    uint16_t h8 = (uint16_t)(ptr[8] | (ptr[9] << 8));
    if (h8 != 0)
        return 0;
    return ptr[10] == 0;
}

/* 0x105EC */
uint32_t field_type_valid_105ec(const uint8_t *ptr) {
    if (ptr[4] > 14)
        return 0;
    uint8_t t = ptr[5];
    return ((t & 0xDFu) == 16 || t == 32 || t == 244) ? 1u : 0u;
}

/* 0x1061C */
void clear_and_rearm_1061c(const sc_env_t *e) {
    *FLAG_BFB8 = 0;
    e->arm_90b0(e->self_1061c);   /* tail call */
}
