#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error "This candidate requires 8-bit bytes"
#endif

enum branch_result { FALLTHROUGH, TAKEN };

struct branch_output {
    uint32_t a5;
    enum branch_result branch;
};

struct branch_output candidate(uint32_t a3)
{
    struct branch_output result;
    result.a5 = UINT32_C(1039);
    result.branch = (uintmax_t)result.a5 < (uintmax_t)a3 ? TAKEN : FALLTHROUGH;
    return result;
}
