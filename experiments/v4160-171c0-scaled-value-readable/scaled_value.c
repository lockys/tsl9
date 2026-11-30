/* Readable C for original v4.1.60 0x171C0..0x171DC (image base 0x8000): a small scaling helper. It calls a function
 * supplied by the caller in register a5 with (gp[365], 1), then scales the result: multiply by 10, shift right by 4
 * (i.e. * 10 / 16), add 50, and return. All arithmetic is 32-bit (the multiply keeps the low 32 bits).
 * Offline structural description only. */
#include <stdint.h>

/* fn is the pointer passed in register a5 */
uint32_t scaled_value_171c0(uint32_t (*fn)(uint32_t a0, uint32_t a1), uint8_t gp365) {
    uint32_t r = fn(gp365, 1);
    return ((r * 10u) >> 4) + 50u;
}
