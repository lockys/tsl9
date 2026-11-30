/* Readable C for original v4.1.60 0x16A7C..0x16B08 (image base 0x8000): polls a 13-byte response from the I/O device
 * (via the byte primitive 0x16896) and conditionally registers a discovered entry. It writes a control value to MMIO
 * 0x40010814 ((which==1)?16:1), transfers 3 and `param`, reads 13 bytes, writes 17 to MMIO 0x40010810, then if the
 * response is well-formed -- (buf[1] & 24) == 0 and ((buf[4] & 15) - 1) <= 7 -- registers it via 0x12BC8 with id =
 * (buf[0] << 3) | (buf[1] >> 5), a pointer to buf[5], and `which`. Offline structural description only.
 */
#include <stdint.h>

#define REG_A ((volatile uint32_t *)0x40010814u)
#define REG_B ((volatile uint32_t *)0x40010810u)

typedef struct {
    uint32_t (*io_16896)(uint32_t a0);                               /* 0x16896 */
    void (*register_12bc8)(uint32_t id, const void *rec, uint32_t which);  /* 0x12BC8 */
} pr_env_t;

void poll_register_16a7c(const pr_env_t *e, uint32_t which, uint32_t param) {
    *REG_A = (which == 1) ? 16 : 1;

    e->io_16896(3);
    e->io_16896(param);

    uint8_t buf[13];
    for (int i = 0; i < 13; i++)
        buf[i] = (uint8_t)e->io_16896(0);

    *REG_B = 17;

    if ((buf[1] & 24) == 0 && (uint8_t)((buf[4] & 15) - 1) <= 7) {
        uint32_t id = ((uint32_t)buf[0] << 3) | (buf[1] >> 5);
        e->register_12bc8(id, &buf[5], which);
    }
}
