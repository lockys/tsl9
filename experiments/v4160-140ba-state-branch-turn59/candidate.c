/* Partial value contract only; no memory accesses or target execution. */
#include <stdint.h>

struct result_140ba {
    uint32_t s1, a3, a4, a5, next_pc;
};

struct result_140ba branch_140ba(uint32_t s1, uint16_t ram_2000c796)
{
    struct result_140ba r = {s1, ram_2000c796, 0x2000c794u,
                             0x2000c794u, 0x140d0u};
    if (s1 == ram_2000c796) r.next_pc = 0x141acu;
    return r;
}
