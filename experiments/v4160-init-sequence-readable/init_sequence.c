#include <stdint.h>

/* Offline architectural projection of original 0x9250..0x9290. Callees are boundaries, never invoked.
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

enum { INIT_CALLS = 14 };

static const uint32_t call_pc[INIT_CALLS] = {
    0x9254, 0x9258, 0x925c, 0x9260, 0x9264, 0x9268, 0x926a,
    0x926e, 0x9270, 0x9274, 0x9278, 0x927c, 0x9280, 0x9284 };
static const uint32_t call_ret[INIT_CALLS] = {
    0x9258, 0x925c, 0x9260, 0x9264, 0x9268, 0x926a, 0x926e,
    0x9270, 0x9274, 0x9278, 0x927c, 0x9280, 0x9284, 0x9288 };
static const uint32_t call_target[INIT_CALLS] = {
    0x18834, 0x9a42, 0x1973c, 0x9f4c, 0x131c2, 0x8e88, 0x9b4e,
    0x9958, 0x9f12, 0x12d92, 0x14c8a, 0x154a6, 0x17040, 0x173a2 };

API uint32_t init_call_count(void) { return INIT_CALLS; }
API uint32_t init_call_pc(uint32_t k) { return call_pc[k]; }

API void init_prologue(state *s, store_fn store, void *ctx) {
    s->r[2] -= UINT32_C(16);
    store(ctx, s->r[2] + UINT32_C(12), s->r[1]);
    s->pc = UINT32_C(0x9254);
}

API void init_call(state *s, uint32_t k) {
    s->r[1] = call_ret[k];
    s->pc = call_target[k];
}

API void init_epilogue(state *s, load_fn load, void *ctx) {
    s->r[1] = load(ctx, s->r[2] + UINT32_C(12));
    s->r[2] += UINT32_C(16);
    s->pc = UINT32_C(0x17bf6);
}
