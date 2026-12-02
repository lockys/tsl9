#include "model.h"
static uint32_t word(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static void store(uint8_t *p, uint32_t x) {
    p[0]=(uint8_t)x; p[1]=(uint8_t)(x>>8); p[2]=(uint8_t)(x>>16); p[3]=(uint8_t)(x>>24);
}
void pack_frame(uint8_t frame[60], uint32_t sp, struct outcome *out) {
    uint32_t x=word(frame+39), y=word(frame+43);
    store(frame+52,x); store(frame+56,y);
    out->a0=1; out->a1=5; out->a2=sp+36u;
    out->a4=(uint32_t)frame[46]<<24; out->a5=y;
}
