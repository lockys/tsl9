#include <stdint.h>
typedef struct { uint32_t sp, s0, ra, a0, a1, a2, a5, pc; } state;
typedef uint32_t (*mem_fn)(void *, uint32_t, uint32_t, uint32_t, uint32_t);
#ifdef __cplusplus
extern "C"
#endif
__declspec(dllexport) void restore_12a5e_next(state *s, mem_fn mem, void *ctx) {
    s->ra = mem(ctx, s->sp + 44u, 4u, 0u, 0u);
    s->s0 = mem(ctx, s->sp + 40u, 4u, 0u, 0u);
    s->sp += 48u;
    s->pc = s->ra & ~1u;
}
