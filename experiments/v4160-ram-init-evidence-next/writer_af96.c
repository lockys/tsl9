/* Local RV32 slice projection; callbacks model successful byte accesses. */
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
__declspec(dllexport)
#endif
void writer_af96(uint32_t s0, uint8_t (*read8)(void *, uint32_t),
                 void (*write8)(void *, uint32_t, uint8_t), void *ctx,
                 uint32_t *pc, uint32_t *a2, uint32_t *a5)
{
    uint32_t value = read8(ctx, s0 + UINT32_C(3));
    uint32_t old = read8(ctx, UINT32_C(0x2000bee7));
    value >>= 4;
    if (old == value) {
        *pc = UINT32_C(0xaff6);
        *a2 = value;
        *a5 = old;
    } else {
        write8(ctx, UINT32_C(0x2000bee7), (uint8_t)value);
        *pc = UINT32_C(0xafa0);
        *a2 = value & 3u;
        *a5 = UINT32_C(0x2000bf96);
    }
}
#ifdef __cplusplus
}
#endif
