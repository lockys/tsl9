#include <stdint.h>

/* Offline architectural projection of original 0x8180..0x81AA. Callees are boundaries, never invoked.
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

enum { SP = 2, RA = 1, S0 = 8, S1 = 9, S2 = 18, A5 = 15 };

/* 8180..8198: save S0/S1/S2/RA, then S2 = 0x20000000, S1 = 0x40003000, S0 = 0xaaaa. */
API void loop_prologue(state *s, store_fn store, void *ctx) {
    s->r[SP] -= UINT32_C(16);
    store(ctx, s->r[SP] + UINT32_C(8), s->r[S0]);
    s->r[S0] = UINT32_C(0xb000);
    store(ctx, s->r[SP] + UINT32_C(4), s->r[S1]);
    store(ctx, s->r[SP], s->r[S2]);
    store(ctx, s->r[SP] + UINT32_C(12), s->r[RA]);
    s->r[S2] = UINT32_C(0x20000000);
    s->r[S1] = UINT32_C(0x40003000);
    s->r[S0] = s->r[S0] + UINT32_C(0xfffffaaa);
    s->pc = UINT32_C(0x8198);
}

/* 8198..819E: call the function pointer stored at *S2; bit0 of the target is cleared. */
API void loop_indirect_call(state *s, load_fn load, void *ctx) {
    s->r[A5] = load(ctx, s->r[S2]);
    s->r[RA] = UINT32_C(0x819e);
    s->pc = s->r[A5] & ~UINT32_C(1);
}

/* 819E..81A6: two direct calls; k = 0 at 819E, k = 1 at 81A2. */
API void loop_direct_call(state *s, uint32_t k) {
    s->r[RA] = k ? UINT32_C(0x81a6) : UINT32_C(0x81a2);
    s->pc = k ? UINT32_C(0x12c58) : UINT32_C(0x17002);
}

/* 81A6..81AA: store S0 at *S1 and loop back to 8198. */
API void loop_tail(state *s, store_fn store, void *ctx) {
    store(ctx, s->r[S1], s->r[S0]);
    s->pc = UINT32_C(0x8198);
}
