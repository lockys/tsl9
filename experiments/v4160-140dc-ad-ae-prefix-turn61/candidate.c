#include <stdint.h>

typedef enum { PATH_AD, PATH_OTHER, PATH_AE_CALL, PATH_AE_NONZERO, PATH_AE_ZERO } path_t;
typedef struct { path_t path; uint32_t pc, a0, a1; } result_t;

/* phase2==0 stops at the call; phase2==1 supplies its opaque return value. */
result_t prefix(uint32_t a1, uint32_t a2, uint32_t a3,
                uint32_t phase2, uint32_t call_return)
{
    result_t r = { PATH_OTHER, UINT32_C(0x140ba), 0u, 0u };
    if (a1 == UINT32_C(0xad)) {
        r.path = PATH_AD; r.pc = UINT32_C(0x1417a);
    } else if (a1 == UINT32_C(0xae)) {
        r.path = PATH_AE_CALL; r.pc = UINT32_C(0x92f2);
        r.a0 = a2; r.a1 = a3 & UINT32_C(0xff);
        if (phase2 == 1u) {
            r.path = call_return != 0u ? PATH_AE_NONZERO : PATH_AE_ZERO;
            r.pc = call_return != 0u ? UINT32_C(0x14098) : UINT32_C(0x140f8);
        }
    }
    return r;
}
