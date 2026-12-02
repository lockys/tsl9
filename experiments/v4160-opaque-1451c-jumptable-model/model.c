#include "model.h"
uint32_t continuation(uint32_t regs[32], const uint8_t table[20]) {
    uint32_t base = 0x1451cu + 0x6000u + 0x188u;
    uint32_t offset = regs[15] * 4u;
    uint32_t word = (uint32_t)table[offset] | ((uint32_t)table[offset+1u] << 8) |
                    ((uint32_t)table[offset+2u] << 16) | ((uint32_t)table[offset+3u] << 24);
    regs[14] = base;
    regs[15] = word + base;
    return regs[15] & ~1u;
}
