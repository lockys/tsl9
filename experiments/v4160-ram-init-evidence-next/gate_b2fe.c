/* Offline byte-memory projection of the pinned b2fe instruction slice. */
#include <stdint.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#ifdef __cplusplus
extern "C" {
#endif

typedef uint8_t (*gate_read8)(void *, uint32_t);
typedef void (*gate_write8)(void *, uint32_t, uint8_t);

/* All callbacks succeed. ret_site is zero for the external b340 edge. */
EXPORT uint32_t gate_b2fe(uint32_t gp, uint32_t a0, uint32_t ra,
                          gate_read8 read8, gate_write8 write8, void *ctx,
                          uint32_t *ret_site)
{
    uint8_t raw = read8(ctx, (uint32_t)(a0 + 3u));
    uint8_t state = read8(ctx, (uint32_t)(gp + 199u));
    uint32_t k = (uint32_t)raw & 7u;
    write8(ctx, (uint32_t)(gp + 352u), (uint8_t)(state == 4u));
    *ret_site = 0u;
    if (k == 0u) {
        if (state != 4u) return 0xb340u;
        write8(ctx, (uint32_t)(gp + 199u), 0u);
        *ret_site = 0xb320u;
    } else if (k == 5u) {
        if (state == 4u) *ret_site = 0xb370u;
        else {
            write8(ctx, (uint32_t)(gp + 199u), (uint8_t)(state + 1u));
            *ret_site = 0xb334u;
        }
    } else {
        if (k == 4u && state == 4u) return 0xb340u;
        *ret_site = 0xb370u;
    }
    return ra & ~UINT32_C(1);
}
#ifdef __cplusplus
}
#endif
