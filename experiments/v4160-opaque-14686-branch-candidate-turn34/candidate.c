#include <limits.h>
#if CHAR_BIT != 8
#error "branch_14686 requires 8-bit bytes"
#endif
#include <stdint.h>

struct branch_registers {
    uint32_t x14;
    uint32_t x15;
};

/* Only the fallthrough segment [0x14686, 0x14696), on successful loads.
 * stack points at the byte corresponding to entry sp, with at least 46
 * accessible bytes; effective addresses are sp+45 and sp+44, respectively.
 * Both accesses are byte-aligned (no stronger alignment required). The two
 * bytes form a portable little-endian value; no host-endian word load occurs.
 * The caller supplies memory as it exists at entry, including any prior changes.
 * No memory is written; all registers other than x14 and x15 are unchanged.
 */
struct branch_registers branch_14686(const unsigned char *stack)
{
    uint32_t high = stack[45];
    uint32_t low = stack[44];
    struct branch_registers out;
    out.x14 = low;
    out.x15 = ((high << 8) | low) & UINT32_C(1023);
    return out;
}
