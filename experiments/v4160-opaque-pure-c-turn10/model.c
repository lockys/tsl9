#include <stdint.h>

struct outcome { uint32_t a0, a1, a2, a4, a5; };
#ifdef __cplusplus
extern "C"
#endif
void pack_frame(uint8_t frame[60], uint32_t sp, struct outcome *out)
{
    uint32_t x = 0, y = 0;
    unsigned i;
    for (i = 0; i < 4; ++i) {
        x |= (uint32_t)frame[39 + i] << (8 * i);
        y |= (uint32_t)frame[43 + i] << (8 * i);
    }
    for (i = 0; i < 4; ++i) {
        frame[52 + i] = (uint8_t)(x >> (8 * i));
        frame[56 + i] = (uint8_t)(y >> (8 * i));
    }
    out->a0 = 1; out->a1 = 5; out->a2 = sp + 36u;
    out->a4 = y & 0xff000000u; out->a5 = y;
}
