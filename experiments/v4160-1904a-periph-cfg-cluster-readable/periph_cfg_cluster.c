/* Readable C for original v4.1.60 peripheral-config primitives at 0x1904A / 0x19076 / 0x1908C
 * (image base 0x8000). Three small STM32-style register helpers that live right after GPIO_Init.
 * Offline structural description only.
 *
 *   0x1904A(port, line) : AFIO EXTI line source select (GPIO_EXTILineConfig).
 *       AFIO->EXTICR[line >> 2]  (base 0x40010000, EXTICR array at +8) gets its 4-bit field at
 *       (line & 3)*4 cleared and set to `port`.
 *   0x19076(enable)     : PWR backup-domain write access (PWR_BackupAccessCmd).
 *       [0x40007000] (PWR_CR) bit8 (DBP) set when enable != 0, else cleared.
 *   0x1908C(value)      : RCC CFGR [15:14] field update.
 *       [0x40021004] (RCC_CFGR) bits 14..15 cleared, then OR'd with `value`.
 */
#include <stdint.h>

#define AFIO_BASE  0x40010000u    /* EXTICR[] at +8 (0x40010008..) */
#define PWR_CR     ((volatile uint32_t *)0x40007000u)
#define PWR_DBP    0x100u
#define RCC_CFGR   ((volatile uint32_t *)0x40021004u)
#define RCC_FIELD  0xC000u        /* bits 15:14 */

void afio_exti_line_config_1904a(uint32_t port, uint32_t line) {
    volatile uint32_t *exticr =
        (volatile uint32_t *)(AFIO_BASE + (line & 0xFCu) + 8u);
    uint32_t sh = (line & 3u) << 2;
    uint32_t v = *exticr;
    v &= ~(0xFu << sh);
    v |= (port << sh);
    *exticr = v;
}

void pwr_backup_access_cmd_19076(uint32_t enable) {
    uint32_t cr = *PWR_CR;
    if (enable) {
        cr |= PWR_DBP;
    } else {
        cr &= ~PWR_DBP;
    }
    *PWR_CR = cr;
}

void rcc_cfgr_field_1908c(uint32_t value) {
    uint32_t cfgr = *RCC_CFGR;
    cfgr &= ~RCC_FIELD;
    cfgr |= value;
    *RCC_CFGR = cfgr;
}
