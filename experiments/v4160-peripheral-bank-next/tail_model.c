#include <stdint.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read_fn)(void *, uint32_t, uint32_t);
typedef void (*write_fn)(void *, uint32_t, uint32_t, uint32_t);
/* 18cec inclusive through 18d0e exclusive. */
EXPORT void tail_model(uint32_t a1, uint32_t a5, uint32_t a4, read_fn rd,
                       write_fn wr, void *ctx, uint32_t *out) {
    uint32_t a2;
    wr(ctx, a5 + UINT32_C(384), 4, a4);
    a4 = rd(ctx, a1 + UINT32_C(10), 1) & UINT32_C(15);
    wr(ctx, a1 + UINT32_C(10), 1, a4);
    a2 = rd(ctx, a5 + UINT32_C(388), 4) & ~UINT32_C(15);
    wr(ctx, a5 + UINT32_C(388), 4, a2);
#ifdef TAIL_MUTANT
    /* Incorrectly reuse the first read instead of performing the second. */
#else
    a2 = rd(ctx, a5 + UINT32_C(388), 4);
#endif
    a4 |= a2;
    wr(ctx, a5 + UINT32_C(388), 4, a4);
    out[0] = a2; out[1] = a4;
}
#ifdef __cplusplus
}
#endif
