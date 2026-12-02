#include <stdint.h>
/* One synthetic iteration of 0x148b4..0x1491a, not a callable firmware ABI.
 * The caller supplies the successful lhu result. No loads, stores, faults,
 * concurrency, caller reachability or buffer-capacity claims are modeled.
 * out: read address, destination present, destination address, stored value,
 * next a2/a3/a4/a5, continuation PC. Unsigned arithmetic wraps modulo 2^32. */
#ifdef __cplusplus
extern "C" {
#endif
__declspec(dllexport) void classify_step(uint32_t sp, uint32_t s0, uint32_t a2,
    uint32_t a3, uint32_t a4, uint32_t a5, uint32_t a0, uint32_t a6,
    uint32_t a7, uint16_t loaded, uint32_t out[9])
{
    uint32_t index = a2 + 1u;
    uint32_t value = loaded;
    out[0] = s0 + (index << 1);
    out[1] = 0u; out[2] = 0u; out[3] = 0u;
    if (value <= a0) {
        out[1] = 1u; out[2] = sp + 48u + (a3 << 1); out[3] = value;
        a3 = (a3 + 1u) & 255u;
    } else if ((value & a6) != 0u) {
        out[1] = 1u; out[2] = sp + 24u + (a4 << 1); out[3] = value;
        a4 = (a4 + 1u) & 255u;
    } else if ((value & a7) != 0u) {
        out[1] = 1u; out[2] = sp + 36u + (a5 << 1); out[3] = value;
        a5 = (a5 + 1u) & 255u;
    }
    out[4] = index & 255u; out[5] = a3; out[6] = a4; out[7] = a5;
    out[8] = UINT32_C(0x1488e);
}
#ifdef __cplusplus
}
#endif
