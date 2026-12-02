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
EXPORT void pack_model(uint32_t a1, uint32_t a5, uint32_t a3, read_fn rd,
                       write_fn wr, void *ctx, uint32_t *out) {
    uint32_t a2, a4;
    a2 = rd(ctx, a1 + 12u, 1); a4 = rd(ctx, a1 + 11u, 1);
    a2 = (a2 << 8) | a4;
    a4 = rd(ctx, a1 + 13u, 1); a2 |= a4 << 16;
    a4 = rd(ctx, a1 + 14u, 1); a4 = (a4 << 24) | a2;
    wr(ctx, a5 + 392u, 4, a4);
    a2 = rd(ctx, a1 + 16u, 1); a4 = rd(ctx, a1 + 15u, 1);
    a2 = (a2 << 8) | a4;
    a4 = rd(ctx, a1 + 17u, 1); a2 |= a4 << 16;
    a4 = rd(ctx, a1 + 18u, 1); a4 = (a4 << 24) | a2;
    wr(ctx, a5 + 396u, 4, a4);
    a4 = rd(ctx, a5 + 384u, 4);
    a4 |= 1u; wr(ctx, a5 + 384u, 4, a4);
    out[0] = a3; out[1] = a2; out[2] = a4;
}
#ifdef __cplusplus
}
#endif
