/* Static partial contract; not a callable replacement for the firmware. */
#include <stdint.h>

enum edge { EDGE_1408E, EDGE_140A6, EDGE_140BA };
struct entry_result {
    enum edge edge;
    uint32_t s1, s0, s2;
    uint32_t a0, a1, a2, a3;
    uint32_t call_target; /* 0 means no call represented */
};

struct entry_result entry_14062(uint32_t a0, uint32_t a1,
                                uint32_t a2, uint32_t a3)
{
    struct entry_result r = { EDGE_140BA, a0, a2, a3, a0, a1, a2, a3, 0 };
    if (a1 == 0x55) r.edge = EDGE_1408E;
    else if (a1 > 0x55) r.edge = EDGE_140A6;
    else if (a1 == 0x45) r.edge = EDGE_1408E;
    else if (a1 < 0x45) r.edge = EDGE_140BA;
    else if (((a1 - 0x52u) & 0xffu) > 1u) r.edge = EDGE_140BA;
    else r.edge = EDGE_1408E;
    if (r.edge == EDGE_1408E) {
        r.a3 = r.s2;
        r.a2 = r.s0;
        r.a0 = r.s1;
        r.call_target = 0x9c4a;
    }
    return r;
}
