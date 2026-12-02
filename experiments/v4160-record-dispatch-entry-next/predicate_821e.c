#include <stdint.h>
#ifdef __cplusplus
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT __declspec(dllexport)
#endif
typedef struct { uint32_t gp, ra, a0, a4, a5, pc; } predicate_state;
typedef uint32_t (*read_mem)(void *, uint32_t, uint32_t);
/* Successful synchronous reads; callback must not mutate state or escape. */
EXPORT void predicate_821e(predicate_state *s, read_mem read, void *ctx) {
    uint32_t index = s->a0;
    s->a5 = read(ctx, s->gp + 84u, 4u);
    s->a4 = read(ctx, s->a5 + 4u, 1u) & 255u;
    s->a5 = 0;
    s->a4 &= 8u;
    if (!s->a4) {
        s->a4 = 2;
        if (index <= 2u) {
            s->a5 = read(ctx, s->gp + 193u + index, 1u) & 255u;
            s->a5 = s->a5 < 3u;
        }
    }
    s->a0 = s->a5;
    s->pc = s->ra & ~1u;
}
