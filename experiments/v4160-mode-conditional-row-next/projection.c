/* Ordered byte callbacks describe a synthetic address space, not native pointers. */
typedef unsigned int u32;
typedef unsigned char u8;
typedef u8 (*read_byte)(void *, u32);
typedef void (*write_byte)(void *, u32, u8);
#ifdef __cplusplus
extern "C" {
#endif
__declspec(dllexport) int consumer(void *ctx, read_byte rd, write_byte wr,
                                   u32 record, u32 *lookup)
{
    const u32 state = 0x2000bf38u, table = 0x1a078u;
    u32 phase, mode, v, count, t;
    if (!rd(ctx, state)) return 0;
    phase = rd(ctx, state + 2);
    v = rd(ctx, record + 4);
    if (phase != 255) {
        wr(ctx, state + 2, (u8)((phase + 1) % 3));
        if (phase) { mode = 0; goto selected; }
    }
    count = rd(ctx, state + 3);
    mode = rd(ctx, state + 1);
    count = (count - 1) & 255;
    wr(ctx, state + 3, (u8)count);
    if (!count) wr(ctx, state, 0);
selected:
    if (mode == 5) {
        t = rd(ctx, record + 5);
        v &= 0x8f;
        wr(ctx, record + 5, (u8)((t & 0xfc) | 1));
    } else {
        v = (v & 0x8f) | ((mode & 7) << 4);
    }
    wr(ctx, record + 4, (u8)v);
    v = rd(ctx, record + 4);
    v = (v & 0xf0) | ((v + 1) & 15);
    wr(ctx, record + 4, (u8)v);
    *lookup = table + 16 * mode + (v & 15);
    t = rd(ctx, *lookup);
    wr(ctx, record + 3, (u8)t);
    return 1;
}
#ifdef __cplusplus
}
#endif
