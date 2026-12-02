/* Normalized continuation, not the original machine-state ABI. */
typedef unsigned char u8;
typedef unsigned int u32;
struct outcome { u32 a0, a1, a2, a4, a5; };
static u32 word(const u8 *p) {
    return (u32)p[0] | (u32)p[1]<<8 | (u32)p[2]<<16 | (u32)p[3]<<24;
}
static void store(u8 *p, u32 x) {
    p[0]=(u8)x; p[1]=(u8)(x>>8); p[2]=(u8)(x>>16); p[3]=(u8)(x>>24);
}
void continuation(u8 frame[60], u32 sp, struct outcome *out) {
    u32 x=word(frame+39), y=word(frame+43);
    store(frame+52,x); store(frame+56,y);
    out->a0=1; out->a1=5; out->a2=sp+36u;
    out->a4=(u32)frame[46]<<24; out->a5=y;
}
