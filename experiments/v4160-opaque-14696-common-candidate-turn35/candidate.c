#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error This model requires 8-bit bytes
#endif

/* Ordinary memory only: frame points to at least 72 accessible bytes, with
   bytes 68..71 writable; target address sp+68 is aligned and non-wrapping.
   s is a valid state object disjoint from frame. No concurrent mutation,
   faults, MMIO, or target execution are modeled.
   All other registers, including sp, are unchanged. Before the call only. */
struct state_14696 {
    uint32_t a3;
    uint32_t a4;
    uint32_t a5;
};

void candidate_14696(struct state_14696 *s, unsigned char frame[static 72])
{
    uint32_t word = (uint32_t)frame[68] | ((uint32_t)frame[69] << 8)
                  | ((uint32_t)frame[70] << 16) | ((uint32_t)frame[71] << 24);
    s->a3 = UINT32_C(0xfffc00ff);
    s->a4 = word & s->a3;
    s->a5 = (uint32_t)((uintmax_t)s->a5 << 8) | s->a4;
    frame[68] = (unsigned char)s->a5;
    frame[69] = (unsigned char)(s->a5 >> 8);
    frame[70] = (unsigned char)(s->a5 >> 16);
    frame[71] = (unsigned char)(s->a5 >> 24);
}
