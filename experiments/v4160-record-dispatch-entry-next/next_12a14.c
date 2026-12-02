#include <stdint.h>
#ifdef __cplusplus
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT __declspec(dllexport)
#endif

typedef struct { uint32_t sp, s0, ra, gp, a0, a4, a5, pc; } next_state;
typedef uint16_t (*read_half)(void *, uint32_t);
/* Synchronous, successful read; callback must not mutate state. */
EXPORT void next_12a14(next_state *s, read_half read16, void *ctx) {
    if (s->a0 == 0) {
        s->a4 = read16(ctx, s->s0);
        s->a5 = 1;
        if (s->a4 != s->a5) { s->pc = 0x12a5e; return; }
    }
    s->a0 = 0;
    s->ra = 0x12a26;
    s->pc = 0x821e;
}
