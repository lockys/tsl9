/* Bounded static edge contract, not a firmware replacement. */
#include <stdint.h>

enum edge { EDGE_1408E, EDGE_140BA, EDGE_140DC, EDGE_14122 };
struct result {
    enum edge edge;
    uint32_t a0, a1, a2, a3;
    uint32_t call_target; /* represented only on the 1408e edge */
};

struct result dispatch_contract(uint32_t a0, uint32_t a1,
                                uint32_t a2, uint32_t a3)
{
    struct result r = { EDGE_140BA, a0, a1, a2, a3, 0 };
    if (a1 == 0x55u) r.edge = EDGE_1408E;
    else if (a1 > 0x55u) {
        if (a1 == 0xa8u) r.edge = EDGE_14122;
        else if (a1 > 0xa8u) r.edge = EDGE_140DC;
        else if (a1 == 0x57u) r.edge = EDGE_1408E;
    } else if (a1 == 0x45u) r.edge = EDGE_1408E;
    else if (a1 < 0x45u) r.edge = EDGE_140BA;
    else if (((a1 - 0x52u) & 0xffu) <= 1u) r.edge = EDGE_1408E;
    if (r.edge == EDGE_1408E) r.call_target = 0x9c4au;
    return r;
}
