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
/* Bounded callback projection, not the firmware ABI. A size-1 read must
 * return a zero-extended byte; reads and writes must complete successfully. */
EXPORT void writer_candidate(uint32_t base, uint32_t input, uint32_t a6,
                             read_fn rd, write_fn wr, void *ctx, uint32_t *out) {
    uint32_t bank, port, a0, a2, a4;
    if (rd(ctx, base + 8u, 4) & (1u << 26)) bank = 0;
    else if (rd(ctx, base + 8u, 4) & (1u << 27)) bank = 1;
    else if (rd(ctx, base + 8u, 4) & (1u << 28)) bank = 2;
    else { out[0] = 4; return; }
    port = base + (bank << 4);
    a4 = rd(ctx, port + 384u, 4) & 1u;
    wr(ctx, port + 384u, 4, a4);
    a2 = rd(ctx, input + 8u, 1);
    a0 = rd(ctx, input + 9u, 1);
    if (a2) {
        a4 = rd(ctx, input + 4u, 4);
        a6 = rd(ctx, port + 384u, 4);
        a4 = (a4 << 3) | a0 | a2 | a6;
    } else {
        a4 = rd(ctx, input, 4);
        a2 = rd(ctx, port + 384u, 4);
        a4 = (a4 << 21) | a0 | a2;
    }
    wr(ctx, port + 384u, 4, a4);
    a4 = rd(ctx, input + 10u, 1) & 15u;
    wr(ctx, input + 10u, 1, a4);
    a2 = rd(ctx, port + 388u, 4) & ~15u;
    wr(ctx, port + 388u, 4, a2);
    a2 = rd(ctx, port + 388u, 4);
    wr(ctx, port + 388u, 4, a4 | a2);
    a2 = rd(ctx, input + 12u, 1); a4 = rd(ctx, input + 11u, 1);
    a2 = (a2 << 8) | a4;
    a4 = rd(ctx, input + 13u, 1); a2 |= a4 << 16;
    a4 = rd(ctx, input + 14u, 1); a4 = (a4 << 24) | a2;
    wr(ctx, port + 392u, 4, a4);
    a2 = rd(ctx, input + 16u, 1); a4 = rd(ctx, input + 15u, 1);
    a2 = (a2 << 8) | a4;
    a4 = rd(ctx, input + 17u, 1); a2 |= a4 << 16;
    a4 = rd(ctx, input + 18u, 1); a4 = (a4 << 24) | a2;
    wr(ctx, port + 396u, 4, a4);
    a4 = rd(ctx, port + 384u, 4) | 1u;
    wr(ctx, port + 384u, 4, a4);
    out[0] = bank; out[1] = input; out[2] = a2; out[3] = bank;
    out[4] = a4; out[5] = port; out[6] = a6;
}
#ifdef __cplusplus
}
#endif
