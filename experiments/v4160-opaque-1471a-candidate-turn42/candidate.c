#include <limits.h>
#include <stdint.h>
#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif

struct result_1471a { uint32_t a0, a1, a2, a3, a4, a5; };

/* frame has at least 77 bytes; see README for the complete contract. */
struct result_1471a candidate_1471a(unsigned char frame[77], uint32_t call_result,
                                   uint32_t s1, uint32_t target_sp)
{
    struct result_1471a r;
    uintmax_t word = (uintmax_t)frame[72] | ((uintmax_t)frame[73] << 8) |
                     ((uintmax_t)frame[74] << 16) | ((uintmax_t)frame[75] << 24);
    r.a4 = (uint32_t)((uintmax_t)call_result << 14);
    r.a5 = (uint32_t)((word & UINT32_C(0x3fff)) | r.a4);
    frame[72] = (unsigned char)r.a5;
    frame[73] = (unsigned char)((uintmax_t)r.a5 >> 8);
    frame[74] = (unsigned char)((uintmax_t)r.a5 >> 16);
    frame[75] = (unsigned char)((uintmax_t)r.a5 >> 24);
    frame[76] = (unsigned char)((uintmax_t)call_result >> 18);
    r.a3 = 29;
    r.a2 = (uint32_t)((uintmax_t)target_sp + 48);
    r.a1 = 208;
    r.a0 = s1;
    return r;
}
