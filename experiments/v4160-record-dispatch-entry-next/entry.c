#include <stdint.h>

/* A callback owns the entire 32-bit address space; stores are ordered. */
typedef void (*store_fn)(void *, uint32_t, uint32_t, uint32_t);
typedef struct { uint32_t sp, s0, ra, a0, pc; } state;
#ifdef __cplusplus
extern "C"
#endif
__declspec(dllexport) void entry(state *s, store_fn store, void *ctx) {
    uint32_t sp = s->sp - UINT32_C(48);
    store(ctx, sp + UINT32_C(40), 4, s->s0);
    store(ctx, sp + UINT32_C(44), 4, s->ra);
    s->sp = sp;
    s->s0 = s->a0;
    s->ra = UINT32_C(0x12a14);
    s->pc = UINT32_C(0x81aa);
}
