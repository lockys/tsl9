#include <stdint.h>
#include <limits.h>

#if CHAR_BIT != 8
#error "This contract requires 8-bit bytes"
#endif

/* The caller supplies the single ordered 16-bit read at (gp + 154) mod 2^32.
 * It must be readable without a trap and represent that access, not an
 * aliased C object access. No stack access occurs in this prefix. */
struct prefix_output { uint32_t x15; uint32_t x14; uint32_t sp; };
struct prefix_output prefix_8a96(uint16_t gp_read_154, uint32_t x14, uint32_t sp)
{
    struct prefix_output out = { (uint32_t)gp_read_154, x14, sp };
    return out;
}
