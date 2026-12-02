#include <stdint.h>

typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t phase, s1; } state;
typedef struct { uint32_t target, resume; word a0, a1, a2; } event;

/* phase is the next event; phase 2 requires the return from 0x81aa. */
event next(state *s, uint32_t return_81aa)
{
    event e = { 0u, 0u, { 0u, 0u }, { 0u, 0u }, { 0u, 0u } };
    if (s->phase == 0u) {
        e.target = UINT32_C(0x90b0); e.resume = UINT32_C(0x14104);
        e.a0.known = 1u; e.a0.value = UINT32_C(0x13f88);
        s->phase = 1u;
    } else if (s->phase == 1u) {
        e.target = UINT32_C(0x81aa); e.resume = UINT32_C(0x14108);
        s->phase = 2u;
    } else if (s->phase == 2u && return_81aa != 0u) {
        e.target = UINT32_C(0x9ef0); e.resume = UINT32_C(0x14110);
        e.a0.known = 1u; e.a0.value = 0u;
        s->phase = 3u;
    } else if (s->phase == 3u) {
        e.target = UINT32_C(0xe20c); e.resume = UINT32_C(0x14114);
        s->phase = 4u;
    } else if (s->phase == 4u || (s->phase == 2u && return_81aa == 0u)) {
        e.target = UINT32_C(0x13f66); e.resume = UINT32_C(0x14120);
        e.a0.known = 1u; e.a0.value = s->s1;
        e.a1.known = 1u; e.a1.value = UINT32_C(0xae);
        e.a2.known = 1u; e.a2.value = 1u;
        s->phase = 5u;
    }
    return e;
}
