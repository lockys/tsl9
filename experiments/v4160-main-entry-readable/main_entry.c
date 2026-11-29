#include <stdint.h>

/* Offline architectural projection. Each callee is a boundary, never invoked.
 * The caller supplies its actual post-callee registers and memory on resumption.
 * Memory callbacks are synchronous and must not modify state or jump out. */
typedef struct { uint32_t r[32], pc; } state;
typedef void (*store_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*load_fn)(void *, uint32_t);
#ifdef __cplusplus
#define API extern "C" __declspec(dllexport)
#else
#define API __declspec(dllexport)
#endif

API void main_entry(state *s, store_fn store, void *ctx) {
    s->r[2] -= UINT32_C(16);
    store(ctx, s->r[2] + UINT32_C(12), s->r[1]);
    s->r[1] = UINT32_C(0x900e);
    s->pc = UINT32_C(0x9250);
}

API void main_after_init(state *s) {
    s->r[1] = UINT32_C(0x9012);
    s->pc = UINT32_C(0x8180);
}

API void main_after_loop(state *s, load_fn load, void *ctx) {
    s->r[1] = load(ctx, s->r[2] + UINT32_C(12));
    s->r[10] = UINT32_C(0);
    s->r[2] += UINT32_C(16);
    s->pc = s->r[1] & ~UINT32_C(1);
}
