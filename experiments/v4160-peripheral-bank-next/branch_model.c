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
/* Entry and exit: a0,a1,a2,a4,a5,a6; other registers are not modeled. */
EXPORT void branch_model(uint32_t *r, read_fn read, void *ctx) {
    uint32_t a2 = r[2], a4, a6 = r[5];
    if (a2) {
        a4 = read(ctx, r[1] + UINT32_C(4), 4);
        a6 = read(ctx, r[4] + UINT32_C(384), 4);
        a4 = (a4 << 3) | r[0] | a2 | a6;
    } else {
#ifndef MUTANT_REORDER
        a4 = read(ctx, r[1], 4);
        a2 = read(ctx, r[4] + UINT32_C(384), 4);
#else
        a2 = read(ctx, r[4] + UINT32_C(384), 4);
        a4 = read(ctx, r[1], 4);
#endif
        a4 = (a4 << 21) | r[0] | a2;
    }
    r[2] = a2; r[3] = a4; r[5] = a6;
}
#ifdef __cplusplus
}
#endif
