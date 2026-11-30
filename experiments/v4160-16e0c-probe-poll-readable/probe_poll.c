/* Readable C for original v4.1.60 0x16E0C..0x16E86 (image base 0x8000): probes the device by sending byte 192 via the
 * byte primitive 0x16896 (framed by MMIO writes to 0x40010814/0x40010810 as in the other I/O sequences), then polls
 * the status (0x16994(which, 14) & 224) until it equals 128, giving up after about 2 ticks (0x81B0). Returns 0 when
 * matched, 1 on timeout. Offline structural description only (neutral probe). */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);                   /* 0x16896 */
    uint32_t (*ticks)(void);                             /* 0x81B0 */
    uint32_t (*read_16994)(uint32_t which, uint32_t a1); /* 0x16994 */
} pp_env_t;

uint32_t probe_poll_16e0c(const pp_env_t *e, uint32_t which) {
    if (which & 1)
        *REG_A = 16;
    if (which & 2)
        *REG_A = 1;

    e->io_16896(192);
    *REG_B = 17;

    uint32_t t0 = e->ticks();
    for (;;) {
        uint32_t t = e->ticks();
        if ((uint32_t)(t - t0) > 2)
            return 1;                      /* timeout */
        if ((e->read_16994(which, 14) & 224) == 128)
            return 0;                      /* matched */
    }
}
