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
/* Successful synthetic accesses only; rd(size=1) must zero-extend. Not the
 * device ABI. Returns 1 for the tail transfer, 0 for the ordinary return. */
EXPORT uint32_t record_decode(uint32_t object, uint32_t gp,
                              read_fn rd, write_fn wr, void *ctx) {
    uint32_t p = gp + 220u, a3, a5, value, changed = 0;
    if (((rd(ctx, p, 4) >> 9) & 1u) == 0) return 0;
    a5 = (rd(ctx, p, 4) >> 10) & 63u;
    if (a5 != 0) {
        a3 = rd(ctx, p, 4) >> 16;
        a5 = (rd(ctx, p + 4u, 4) & 255u) << 16;
        value = a5 | a3;
        wr(ctx, object + 4u, 1, value & 255u);
        wr(ctx, object + 5u, 1, (value >> 8) & 255u);
        wr(ctx, object + 6u, 1, (value >> 16) & 255u);
        changed = 1;
    }
    if (((rd(ctx, p + 4u, 4) >> 8) & 31u) != 0) {
        a5 = (rd(ctx, p + 4u, 4) >> 8) & 31u;
        if (a5 <= 10u) {
            a3 = (rd(ctx, p + 4u, 4) >> 8) & 31u;
            a5 = (rd(ctx, object + 7u, 1) & 127u) + a3 * 10u;
            a5 &= 255u;
            if (a5 > 100u) a5 = 100u;
        } else {
            a3 = (rd(ctx, p + 4u, 4) >> 8) & 31u;
            a5 = 0;
            if (a3 <= 20u) {
                a5 = (((rd(ctx, p + 4u, 4) >> 8) & 31u) - 10u) * 10u;
                a5 &= 255u;
                if (a5 > 100u) a5 = 100u;
            }
        }
        a3 = rd(ctx, object + 7u, 1);
        wr(ctx, object + 7u, 1, (a5 & 127u) | (a3 & 128u));
        changed = 1;
    }
    if (changed && rd(ctx, object + 2u, 1) != 0) {
        a3 = (rd(ctx, p + 4u, 4) >> 13) & 3u;
        a5 = rd(ctx, object + 8u, 1);
        wr(ctx, object + 8u, 1, (a5 & 252u) | a3);
        return 1;
    }
    return 0;
}
#ifdef __cplusplus
}
#endif
