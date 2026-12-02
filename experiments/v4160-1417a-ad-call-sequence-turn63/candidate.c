#include <stdint.h>

typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t phase, s1, a2, a3; } state;
typedef struct { uint32_t target, resume; word a0, a1; } event;

/* Advance only after each reported call returns; phase 1 and 3 take its a0. */
event next(state *s, uint32_t returned_a0)
{
    event e = { 0u, 0u, { 0u, 0u }, { 0u, 0u } };
    if (s->phase == 0u) {
        e.target = UINT32_C(0x92f2); e.resume = UINT32_C(0x14184);
        e.a0.known = 1u; e.a0.value = s->a2;
        e.a1.known = 1u; e.a1.value = s->a3 & UINT32_C(0xff);
        s->phase = 1u;
    } else if (s->phase == 1u && returned_a0 == 0u) {
        e.target = UINT32_C(0x90b0); e.resume = UINT32_C(0x14194);
        e.a0.known = 1u; e.a0.value = UINT32_C(0x13f88);
        s->phase = 2u;
    } else if (s->phase == 2u) {
        e.target = UINT32_C(0x81aa); e.resume = UINT32_C(0x14198);
        s->phase = 3u;
    } else if (s->phase == 3u && returned_a0 != 0u) {
        e.target = UINT32_C(0x9ef0); e.resume = UINT32_C(0x141a0);
        e.a0.known = 1u; e.a0.value = 0u;
        s->phase = 4u;
    } else if (s->phase == 4u || (s->phase == 3u && returned_a0 == 0u)) {
        e.target = UINT32_C(0x1400c); e.resume = UINT32_C(0x141aa);
        e.a0.known = 1u; e.a0.value = s->s1;
        e.a1.known = 1u; e.a1.value = UINT32_C(0xad);
        s->phase = 5u;
    } else if (s->phase == 1u) {
        s->phase = 5u;
    }
    return e;
}
