#include <stdint.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read32_fn)(void *, uint32_t);
/* Return 0,1,2 for the 0x18cc6 boundary; 4 for the synthetic return. */
EXPORT uint32_t select_bank(uint32_t base, read32_fn read32, void *ctx) {
    uint32_t address = base + UINT32_C(8);
#ifdef MUTANT_CACHE
    uint32_t status = read32(ctx, address);
    if (status & (UINT32_C(1) << 26)) return 0;
    if (status & (UINT32_C(1) << 27)) return 1;
    if (status & (UINT32_C(1) << 28)) return 2;
#else
    if (read32(ctx, address) & (UINT32_C(1) << 26)) return 0;
    if (read32(ctx, address) & (UINT32_C(1) << 27)) return 1;
    if (read32(ctx, address) & (UINT32_C(1) << 28)) return 2;
#endif
    return 4;
}
#ifdef __cplusplus
}
#endif
