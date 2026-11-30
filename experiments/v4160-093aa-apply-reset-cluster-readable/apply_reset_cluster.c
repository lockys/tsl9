/* Readable C for original v4.1.60 0x093AA..0x093EC and 0x093EE..0x0940E (image base 0x8000): apply/reset helpers for
 * the config MMIO peripheral at 0x40000400. Offline structural description only.
 *   0x93AA(): if ((*(gp+84))[2] | [0x2000BEC0]) {           // a reconfigure is pending
 *                 [0x2000BEC2] = 0; [0x2000BEC1] = 0; [0x2000BEBC] = 0;   // clear bookkeeping
 *                 [0x40000424] = 0;                          // clear a counter register
 *                 [0x40000400] |= 1;                         // raise the "apply" bit
 *             }
 *   0x93EE(): [0x4000042C] = 0xFFFF; [0x4000043C] = 0; [0x40000400] &= ~1;   // reset the peripheral */
#include <stdint.h>

#define R400 ((volatile uint16_t *)0x40000400u)   /* control */
#define R424 ((volatile uint16_t *)0x40000424u)
#define R42C ((volatile uint16_t *)0x4000042Cu)
#define R43C ((volatile uint16_t *)0x4000043Cu)
#define G_PENDING ((volatile uint8_t *)0x2000BEC0u)

typedef struct { const uint8_t *const *gp84; } ar_env_t;   /* *gp84 -> status struct */

/* 0x93AA */
void apply_config_093aa(const ar_env_t *e) {
    uint8_t s2 = (*e->gp84)[2];
    if ((s2 | *G_PENDING) != 0) {
        *(volatile uint8_t  *)0x2000BEC2u = 0;
        *(volatile uint8_t  *)0x2000BEC1u = 0;
        *(volatile uint32_t *)0x2000BEBCu = 0;
        *R424 = 0;
        *R400 = (uint16_t)(*R400 | 1u);
    }
}

/* 0x93EE */
void reset_config_093ee(void) {
    *R42C = 0xFFFF;
    *R43C = 0;
    *R400 = (uint16_t)(*R400 & (uint16_t)~1u);
}
