/* Readable C for original v4.1.60 0x168DE..0x1693C (image base 0x8000): writes a block to the I/O device via the byte
 * primitive 0x16896. Based on `which`'s low two bits it writes a control value to MMIO 0x40010814 (bit0->16, bit1->1),
 * then transfers command 2 and `param`, then each of the `len` bytes of `buf`, then writes 17 to MMIO 0x40010810.
 * Offline structural description only (neutral I/O block write).
 */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);   /* 0x16896 */
} iw_env_t;

void io_write_block_168de(const iw_env_t *e, uint32_t which, uint32_t param,
                          const uint8_t *buf, uint32_t len) {
    if (which & 1)
        *REG_A = 16;
    if (which & 2)
        *REG_A = 1;

    e->io_16896(2);
    e->io_16896(param);

    for (uint32_t i = 0; i < len; i++)
        e->io_16896(buf[i]);

    *REG_B = 17;
}
