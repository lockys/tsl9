/* Readable C for original v4.1.60 0x1693E..0x16992 (image base 0x8000): a fixed I/O command sequence. Based on
 * `which`'s low two bits it writes a control value to MMIO 0x40010814 (bit0->16, bit1->1), then transfers command 5
 * followed by p1, p2, p3 via the byte primitive 0x16896, then writes 17 to MMIO 0x40010810. Offline structural
 * description only (neutral I/O sequence).
 */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);   /* 0x16896 */
} ic_env_t;

void io_cmd5_1693e(const ic_env_t *e, uint32_t which, uint32_t p1, uint32_t p2, uint32_t p3) {
    if (which & 1)
        *REG_A = 16;
    if (which & 2)
        *REG_A = 1;

    e->io_16896(5);
    e->io_16896(p1);
    e->io_16896(p2);
    e->io_16896(p3);

    *REG_B = 17;
}
