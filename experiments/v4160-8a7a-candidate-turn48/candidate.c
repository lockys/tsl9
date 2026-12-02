#include <stdint.h>
#include <limits.h>

#if CHAR_BIT != 8
#error This bounded candidate requires 8-bit bytes
#endif

/* Only x15 changes. Earlier GP reads remain unknown and are not repeated. */
struct prefix_output { uint32_t x15; };
struct prefix_output prefix_8a7a(void)
{
    struct prefix_output out;
    out.x15 = (uint32_t)(((uintmax_t)16 << 12) - (uintmax_t)2);
    return out;
}
