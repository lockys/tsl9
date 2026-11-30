/* Readable C for original v4.1.60 0x16994..0x169DA (image base 0x8000): an I/O register sequence. Based on the low two
 * bits of `which`, it writes a control value to the MMIO register at 0x40010814, then calls 0x16896 three times (with
 * 3, `param`, then 0), writes 17 to the MMIO register at 0x40010810, and returns the result of the last 0x16896(0)
 * call. Offline structural description only (neutral MMIO sequence).
 */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);   /* 0x16896 */
} io_env_t;

uint32_t io_sequence_16994(const io_env_t *e, uint32_t which, uint32_t param) {
    if (which & 1)
        *REG_A = 16;
    if (which & 2)
        *REG_A = 1;

    e->io_16896(3);
    e->io_16896(param);
    uint32_t r = e->io_16896(0);

    *REG_B = 17;
    return r;
}
