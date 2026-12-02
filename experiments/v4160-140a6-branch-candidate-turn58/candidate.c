/* Partial edge contract, not a firmware replacement. */
#include <stdint.h>

enum edge { EDGE_14122, EDGE_140DC, EDGE_1408E, EDGE_140BA, EDGE_OUTSIDE_CONTRACT };

enum edge branch_140a6(uint32_t a1)
{
    if (a1 <= 0x55u) return EDGE_OUTSIDE_CONTRACT;
    if (a1 == 0xa8u) return EDGE_14122;
    if (a1 > 0xa8u) return EDGE_140DC;
    if (a1 == 0x57u) return EDGE_1408E;
    return EDGE_140BA;
}
