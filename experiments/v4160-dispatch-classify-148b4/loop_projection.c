#include <stdint.h>
/* Synthetic callback-based C projection of 0x1488e and 0x148b4..0x1491a.
 * Memory callbacks must complete normally, implement little-endian halfwords,
 * and preserve byte-level aliases. This is not the original firmware ABI;
 * alignment traps, MMIO, interrupts, real stack capacity and reachability are
 * not modeled. cap limits iterations, not CPU instructions. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint16_t (*read_half)(void *ctx, uint32_t address);
typedef void (*write_half)(void *ctx, uint32_t address, uint16_t value);
__declspec(dllexport) int classify_loop(uint32_t sp, uint32_t s0, uint32_t bound,
    uint32_t cap, read_half read16, write_half write16, void *ctx, uint32_t out[5])
{
    uint32_t index=0, low=0, mask1=0, mask2=0, steps=0;
    while (index < bound && steps < cap) {
        uint32_t value=read16(ctx,s0+2u*(index+1u));
        if (value <= 2047u) {
            write16(ctx,sp+48u+2u*low,(uint16_t)value);
            low=(low+1u)&255u;
        } else if ((value&4096u)!=0u) {
            write16(ctx,sp+24u+2u*mask1,(uint16_t)value);
            mask1=(mask1+1u)&255u;
        } else if ((value&8192u)!=0u) {
            write16(ctx,sp+36u+2u*mask2,(uint16_t)value);
            mask2=(mask2+1u)&255u;
        }
        index=(index+1u)&255u;
        ++steps;
    }
    out[0]=index; out[1]=low; out[2]=mask1; out[3]=mask2; out[4]=steps;
    return index < bound ? 1 : 0; /* capped / gate exit */
}
#ifdef __cplusplus
}
#endif
