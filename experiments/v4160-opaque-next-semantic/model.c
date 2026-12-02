#include "model.h"

/* Conditional RV32 register transition, not a callable firmware function. */
result step(uint32_t a1, uint32_t a4, uint32_t a5) {
    result r;
    r.a4 = a4 + UINT32_C(1);
    r.a5 = a5 + UINT32_C(1);
    r.pc = a1 != r.a4 ? UINT32_C(0x143b6) : UINT32_C(0x14a9e);
    return r;
}
