#include "model.h"

projection_140ba model_140ba(uint32_t s1, uint16_t first, uint16_t second)
{
    projection_140ba r;
    r.s1 = s1;
    r.a3 = first;
    r.a4 = UINT32_C(0x2000c794);
    r.a5 = r.a4;
    r.read2_required = 0;
    if (s1 == r.a3) {
        r.target = UINT32_C(0x141ac);
        return r;
    }
    r.read2_required = 1;
    r.a5 = second;
    if (s1 != r.a5) {
        r.target = UINT32_C(0x14c7e);
        return r;
    }
    r.a5 = 1;
    r.target = UINT32_C(0x141ae);
    return r;
}
