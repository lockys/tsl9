/* Readable C for original v4.1.60 0x188E2..0x1892C (image base 0x8000): a reset-pulse generator keyed on peripheral
 * base address. It pulses (set then immediately clear) a reset bit at 0x4002100C (via helper 0x19160) chosen by which
 * peripheral the caller names:
 *   base == 0x40012400 -> pulse bit 0x200  (0x19160(512, 1);  0x19160(512, 0))
 *   base == 0x40012800 -> pulse bit 0x400  (0x19160(1024, 1); 0x19160(1024, 0))
 *   otherwise          -> no-op
 * 0x19160(mask, flag) sets/clears `mask` in the word at 0x4002100C. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*cond_bits_0c_19160)(uint32_t mask, uint32_t flag);  /* 0x19160 -> [0x4002100C] */
} rp_env_t;

void reset_pulse_188e2(const rp_env_t *e, uint32_t base) {
    uint32_t bit;
    if (base == 0x40012400u)
        bit = 512;       /* 0x200 */
    else if (base == 0x40012800u)
        bit = 1024;      /* 0x400 */
    else
        return;          /* unknown peripheral: nothing to do */

    e->cond_bits_0c_19160(bit, 1);  /* assert reset  */
    e->cond_bits_0c_19160(bit, 0);  /* release reset */
}
