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
/* Entry registers a0, a1, a3; outputs a5, a4, a2, a0 at 0x18cde. */
EXPORT void next_fragment(uint32_t base, uint32_t input, uint32_t bank,
                          read_fn rd, write_fn wr, void *ctx, uint32_t *out) {
    uint32_t a5 = base + (bank << 4);
    uint32_t address = a5 + UINT32_C(384);
    uint32_t a4 = rd(ctx, address, 4) & UINT32_C(1);
    wr(ctx, address, 4, a4);
    uint32_t a2 = rd(ctx, input + UINT32_C(8), 1);
    uint32_t a0 = rd(ctx, input + UINT32_C(9), 1);
    out[0] = a5; out[1] = a4; out[2] = a2; out[3] = a0;
}
#ifdef __cplusplus
}
#endif
