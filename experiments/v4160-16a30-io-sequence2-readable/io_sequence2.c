/* Readable C for original v4.1.60 0x16A30..0x16A7A (image base 0x8000): an I/O register sequence, sibling of 0x16994.
 * Based on the low two bits of `which`, writes a control value to MMIO 0x40010814 (bit0->16, bit1->1), then calls
 * 0x16896 three times (with 2, `a1`, `a2`), writes 17 to MMIO 0x40010810, and returns the result of the last call.
 * The tail target of 0x16B0A. Offline structural description only (neutral MMIO sequence).
 */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);   /* 0x16896 */
} io2_env_t;

uint32_t io_sequence2_16a30(const io2_env_t *e, uint32_t which, uint32_t a1, uint32_t a2) {
    if (which & 1)
        *REG_A = 16;
    if (which & 2)
        *REG_A = 1;

    e->io_16896(2);
    e->io_16896(a1);
    uint32_t r = e->io_16896(a2);

    *REG_B = 17;
    return r;
}
