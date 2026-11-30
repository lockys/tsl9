/* Readable C for original v4.1.60 helpers 0x19142 / 0x19160 / 0x1917E (image base 0x8000): three identical
 * conditional bit-field set/clear routines, each targeting a different word in the 0x40021000 config block.
 * Each takes (mask, flag): flag != 0 sets the mask bits (reg |= mask), flag == 0 clears them (reg &= ~mask).
 *   0x19142 -> [0x4002101C]   0x19160 -> [0x4002100C]   0x1917E -> [0x40021010]
 * Offline structural description only (neutral register access). 0x19142 is the first sub-call of init 0x19B56. */
#include <stdint.h>

static void cond_bits(volatile uint32_t *reg, uint32_t mask, uint32_t flag) {
    if (flag)
        *reg |= mask;
    else
        *reg &= ~mask;
}

/* 0x19142 */
void cond_bits_1c_19142(uint32_t mask, uint32_t flag) {
    cond_bits((volatile uint32_t *)0x4002101Cu, mask, flag);
}

/* 0x19160 */
void cond_bits_0c_19160(uint32_t mask, uint32_t flag) {
    cond_bits((volatile uint32_t *)0x4002100Cu, mask, flag);
}

/* 0x1917E */
void cond_bits_10_1917e(uint32_t mask, uint32_t flag) {
    cond_bits((volatile uint32_t *)0x40021010u, mask, flag);
}
