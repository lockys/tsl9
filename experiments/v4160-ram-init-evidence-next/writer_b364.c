/* Offline projection; callbacks describe byte-addressed abstract memory. */
#include <stdint.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef uint8_t (*writer_read8)(void *, uint32_t);
typedef void (*writer_write8)(void *, uint32_t, uint8_t);

EXPORT uint32_t writer_b364(uint32_t a0, uint32_t ra, writer_read8 read8,
                            writer_write8 write8, void *ctx)
{
    uint32_t b6 = read8(ctx, (uint32_t)(a0 + 6u));
    uint32_t b7 = read8(ctx, (uint32_t)(a0 + 7u));
    uint32_t b8 = read8(ctx, (uint32_t)(a0 + 8u));
    uint32_t value = (b6 >> 6) | (b7 << 2) | ((b8 & 1u) << 10);
    uint32_t low = read8(ctx, UINT32_C(0x2000bef6));
    uint32_t high = read8(ctx, UINT32_C(0x2000bef7));
    uint32_t old = low | (high << 8);
    if (old == value) return ra & ~UINT32_C(1);
    write8(ctx, UINT32_C(0x2000bef6), (uint8_t)value);
    write8(ctx, UINT32_C(0x2000bef7), (uint8_t)(value >> 8));
    return UINT32_C(0x13c4e);
}
#ifdef __cplusplus
}
#endif
