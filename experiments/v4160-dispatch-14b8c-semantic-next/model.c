#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
#if defined(_WIN32)
#define API __declspec(dllexport)
#else
#define API
#endif
typedef uint8_t (*reader)(void *, uint32_t);
/* r points to 32 valid registers, with x0 zero. On the read path read8
 * must be valid, return successfully, and neither mutate r nor introduce
 * other modeled-state effects. Faults and reentrancy are not modeled. */
API uint32_t dispatch(uint32_t *r, reader read8, void *ctx) {
    r[14] = 1;
    if (r[18] <= 1) return 0x14098u;
    r[15] = read8(ctx, r[8]);
    if (r[15] == r[14]) return 0x14bc0u;
    if (r[15] == 0) return 0x14bb8u;
    return 0x14b9cu;
}
#ifdef __cplusplus
}
#endif
