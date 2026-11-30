/* Readable C for original v4.1.60 function at 0x18F88..0x19048 (image base 0x8000).
 * This is the canonical STM32-style GPIO port initializer (GPIO_Init): it programs the 4-bit
 * mode/config nibble for each selected pin into the port's CRL/CRH configuration registers, and for
 * the pull-down / pull-up input modes seeds the pin's initial level via BRR / BSRR.
 *
 * Register bank (a0 = GPIO port):   CRL=+0, CRH=+4, BSRR=+16 (0x10), BRR=+20 (0x14).
 * Init descriptor (a1):             pin_mask=+0 (uint16), speed=+4, mode=+8.
 *
 * mode low nibble is the base config; if bit4 (0x10, "output") is set the speed bits are OR'd in.
 * mode 0x28 (40, input pull-down) -> write pin to BRR (drive low); mode 0x48 (72, input pull-up)
 * -> write pin to BSRR (drive high). Pins 0..7 use CRL (nibble = pos*4); pins 8..15 use CRH
 * (nibble = pos*4 - 32). Offline structural description only.
 */
#include <stdint.h>

typedef struct {
    volatile uint32_t CRL;   /* +0  */
    volatile uint32_t CRH;   /* +4  */
    volatile uint32_t IDR;   /* +8  */
    volatile uint32_t ODR;   /* +12 */
    volatile uint32_t BSRR;  /* +16 */
    volatile uint32_t BRR;   /* +20 */
} gpio_port_t;

typedef struct {
    uint16_t pin_mask;       /* +0 */
    uint16_t _pad;
    uint32_t speed;          /* +4 */
    uint32_t mode;           /* +8 */
} gpio_init_t;

#define MODE_OUTPUT 0x10u
#define MODE_IPD    0x28u    /* input pull-down  -> BRR  */
#define MODE_IPU    0x48u    /* input pull-up    -> BSRR */

void gpio_init_18f88(gpio_port_t *port, const gpio_init_t *cfg) {
    uint32_t mode = cfg->mode;
    uint32_t currentmode = mode & 0x0Fu;
    if (mode & MODE_OUTPUT) {
        currentmode |= cfg->speed;
    }
    uint32_t pins = cfg->pin_mask;

    if (pins & 0xFFu) {                       /* any of pins 0..7 */
        uint32_t crl = port->CRL;
        for (uint32_t pos = 0; pos != 8; pos++) {
            uint32_t pinpos = 1u << pos;
            if ((pins & pinpos) != pinpos) {
                continue;
            }
            uint32_t sh = pos << 2;
            crl = (crl & ~(0xFu << sh)) | (currentmode << sh);
            if (mode == MODE_IPD) {
                port->BRR = pinpos;
            } else if (mode == MODE_IPU) {
                port->BSRR = pinpos;
            }
        }
        port->CRL = crl;
    }

    if (pins > 0xFFu) {                        /* any of pins 8..15 */
        uint32_t crh = port->CRH;
        for (uint32_t pos = 8; pos != 16; pos++) {
            uint32_t pinpos = 1u << pos;
            if ((pins & pinpos) != pinpos) {
                continue;
            }
            uint32_t sh = (pos << 2) - 32u;
            crh = (crh & ~(0xFu << sh)) | (currentmode << sh);
            if (mode == MODE_IPD) {
                port->BRR = pinpos;
            } else if (mode == MODE_IPU) {
                port->BSRR = pinpos;
            }
        }
        port->CRH = crh;
    }
}
