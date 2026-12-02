/* Isolated RV32 state model for [0x8a56,0x8a5a); not an ABI function. */
#include <stdint.h>

struct prefix_state {
    uint32_t x[32];
};

void prefix_8a56(struct prefix_state *state)
{
    /* ADDI a5, zero, 1039. No target-memory access or frame change. */
    state->x[15] = UINT32_C(1039);
}
