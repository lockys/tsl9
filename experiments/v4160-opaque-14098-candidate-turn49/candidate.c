#include <limits.h>
#include <stdint.h>
#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif

struct result_14098 { uint32_t ra, s0, s1, s2, s3, sp; };

/* See README for the frame and target-address preconditions. */
static uint32_t load32(const unsigned char *p)
{
    return (uint32_t)((uintmax_t)p[0] | ((uintmax_t)p[1] << 8) |
                      ((uintmax_t)p[2] << 16) | ((uintmax_t)p[3] << 24));
}

struct result_14098 candidate_14098(const unsigned char frame[192], uint32_t sp)
{
    struct result_14098 r;
    r.ra = load32(frame + 188);
    r.s0 = load32(frame + 184);
    r.s1 = load32(frame + 180);
    r.s2 = load32(frame + 176);
    r.s3 = load32(frame + 172);
    r.sp = (uint32_t)((uintmax_t)sp + 192);
    return r;
}
