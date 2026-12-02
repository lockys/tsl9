#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error This model requires 8-bit bytes
#endif

/* The caller provides a 192-byte frame and disjoint output storage. */
static void put32le(unsigned char *p, uint32_t value)
{
    uintmax_t v = (uintmax_t)value;
    p[0] = (unsigned char)(v & UINTMAX_C(255));
    p[1] = (unsigned char)((v >> 8) & UINTMAX_C(255));
    p[2] = (unsigned char)((v >> 16) & UINTMAX_C(255));
    p[3] = (unsigned char)((v >> 24) & UINTMAX_C(255));
}

void prologue(uint32_t target_sp, uint32_t s0, uint32_t s1, uint32_t s2,
              uint32_t ra, uint32_t s3, unsigned char frame[192],
              uint32_t *adjusted_sp)
{
    *adjusted_sp = (uint32_t)((uintmax_t)target_sp - UINTMAX_C(192));
    put32le(frame + 184, s0);
    put32le(frame + 180, s1);
    put32le(frame + 176, s2);
    put32le(frame + 188, ra);
    put32le(frame + 172, s3);
}
