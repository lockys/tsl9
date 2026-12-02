#include <stdint.h>

/* All addresses are indexes into one shared byte array. */
__declspec(dllexport) int projection(uint8_t *m, unsigned gp, unsigned record) {
    unsigned mode = m[gp + 284];
    int forward = mode == 1 || mode == 2;
    if (forward) {
        unsigned v = m[record + 4];
        m[record + 4] = (uint8_t)((v & 0xf1u) | (mode == 1 ? 2u : 6u));
    }
    unsigned bit = m[record + 4] & 1u;
    if (bit != m[gp + 285]) {
        m[gp + 285] = (uint8_t)bit;
        m[gp + 286] = (uint8_t)bit;
    }
    unsigned current = m[gp + 286];
    if (current != m[gp + 285]) {
        unsigned v = m[record + 4];
        m[record + 4] = (uint8_t)((v & 0xfeu) | (current & 1u));
        return 1;
    }
    return forward;
}
