/* Independent algebraic projection, not an instruction decoder.
   The host must validate the complete image and bytes before calling. */
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#if defined(_WIN32)
#define API __declspec(dllexport)
#else
#define API
#endif
/* Returns 0 on invalid input; target and link are call-boundary outputs. */
API int begin(uint32_t *r, uint32_t start, uint32_t *target, uint32_t *link) {
    if (!r || !target || !link || r[0] != 0) return 0;
    if (start == 0x14bb2u) *target = 0x13084u;
    else if (start == 0x14c78u) *target = 0x12f7au;
    else return 0;
    *link = start + 4u;
    r[1] = *link;
    return 1;
}
/* Provider's state is used as-is, including RA. None is passed as has_pc=0. */
API int resume(uint32_t *r, uint32_t link, int has_pc, uint32_t pc, uint32_t *out) {
    if (!r || !out || r[0] != 0 || (link != 0x14bb6u && link != 0x14c7cu)) return 0;
    if (!has_pc || pc != link) { *out = pc; return 1; }
    r[13] = 0; r[12] = 100; r[11] = 0;
    r[10] = (uint32_t)(0x14c02u + 0xffff5000u - 1524u);
    r[1] = 0x14c0eu;
    *out = 0x9124u;
    return 1;
}
#ifdef __cplusplus
}
#endif
