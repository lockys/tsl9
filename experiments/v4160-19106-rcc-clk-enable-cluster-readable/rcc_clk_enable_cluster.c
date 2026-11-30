/* Readable C for original v4.1.60 RCC peripheral-clock-enable helpers at 0x19106 / 0x19124
 * (image base 0x8000). Two of the STM32-style RCC clock gates in the 0x40021000 block; together
 * with the already-reconstructed 0x19142 (APB1ENR at +0x1C) they form the RCC_*PeriphClockCmd
 * family. Each takes (mask, enable): enable != 0 sets the masked bits, else clears them.
 * Offline structural description only.
 *
 *   0x19106(mask, enable) : RCC AHBENR  [0x40021014] (RCC_AHBENR)  |= / &= ~mask
 *   0x19124(mask, enable) : RCC APB2ENR [0x40021018] (RCC_APB2ENR) |= / &= ~mask
 */
#include <stdint.h>

#define RCC_AHBENR  ((volatile uint32_t *)0x40021014u)
#define RCC_APB2ENR ((volatile uint32_t *)0x40021018u)

void rcc_ahb_clock_cmd_19106(uint32_t mask, uint32_t enable) {
    if (enable) {
        *RCC_AHBENR |= mask;
    } else {
        *RCC_AHBENR &= ~mask;
    }
}

void rcc_apb2_clock_cmd_19124(uint32_t mask, uint32_t enable) {
    if (enable) {
        *RCC_APB2ENR |= mask;
    } else {
        *RCC_APB2ENR &= ~mask;
    }
}
