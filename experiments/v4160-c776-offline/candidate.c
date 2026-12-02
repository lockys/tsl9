/* Bounded callback projection of 0xc776..0xc798; not the firmware ABI.
 * Callbacks model successful 32-bit accesses and cannot observe or modify r;
 * faults, MMIO and the provider are outside this interface. Caller supplies
 * 32 valid registers with r[0]=0 and non-null callbacks. Register arithmetic
 * wraps modulo 2^32. Callback error continuation has no fault semantics. */
#include <stdint.h>
#if defined(_WIN32)
#define API __declspec(dllexport)
#else
#define API
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read32_fn)(void *, uint32_t);
typedef void (*write32_fn)(void *, uint32_t, uint32_t);
API uint32_t c776_enter(uint32_t *r, read32_fn read32, write32_fn write32, void *ctx) {
    uint32_t target = read32(ctx, UINT32_C(0x4004c));
    r[15] = target;
    r[2] -= UINT32_C(16);
    write32(ctx, r[2] + UINT32_C(12), r[1]);
    r[11] = r[10];
    r[12] = UINT32_C(7);
    r[10] = r[3] + UINT32_C(220);
    r[1] = UINT32_C(0xc78a);
    return target & ~UINT32_C(1);
}
API uint32_t c776_resume(uint32_t *r, read32_fn read32, void *ctx) {
    r[1] = read32(ctx, r[2] + UINT32_C(12));
    r[10] = UINT32_C(0x2000c290);
    r[2] += UINT32_C(16);
    return UINT32_C(0xc6a8);
}
#ifdef __cplusplus
}
#endif
