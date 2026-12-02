#include "model.h"
#if defined(_MSC_VER) && !defined(__clang__)
#include <string.h>
#endif
#if VARIANT == 1
#define QUAL volatile
#else
#define QUAL
#endif
static uint32_t word(const QUAL uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
void pack_frame(uint8_t frame[60], uint32_t sp, struct outcome *out) {
    QUAL uint8_t *p=frame;
    uint32_t x=word(p+39), y=word(p+43);
#if VARIANT == 2
    /* memcpy avoids aliasing and object-lifetime violations. This variant requires
       little-endian and 4-byte-aligned frame+52, frame+56. */
#if defined(_MSC_VER) && !defined(__clang__)
    memcpy(frame+52, &x, 4); memcpy(frame+56, &y, 4);
#else
    __builtin_memcpy(__builtin_assume_aligned(frame+52,4), &x, 4);
    __builtin_memcpy(__builtin_assume_aligned(frame+56,4), &y, 4);
#endif
#elif VARIANT == 3
    for (unsigned i=0;i<4;i++) { p[52+i]=(uint8_t)(x>>(8*i)); p[56+i]=(uint8_t)(y>>(8*i)); }
#else
    p[52]=(uint8_t)x; p[53]=(uint8_t)(x>>8); p[54]=(uint8_t)(x>>16); p[55]=(uint8_t)(x>>24);
    p[56]=(uint8_t)y; p[57]=(uint8_t)(y>>8); p[58]=(uint8_t)(y>>16); p[59]=(uint8_t)(y>>24);
#endif
    out->a0=1; out->a1=5; out->a2=sp+36u; out->a4=(y & 0xff000000u); out->a5=y;
}
