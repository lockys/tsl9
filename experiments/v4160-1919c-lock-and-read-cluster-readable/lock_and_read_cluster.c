/* Readable C for original v4.1.60 helpers 0x1919C / 0x191AE / 0x191C6 (image base 0x8000): the lock pair and the
 * rollover-safe 32-bit data read for the peripheral at MMIO 0x40003000. Offline structural description only.
 *   0x1919C  lock   : set bit 4 (0x10) in the status halfword at 0x40002804.
 *   0x191AE  unlock : clear bit 4 (0x10) in the status halfword at 0x40002804.
 *   0x191C6  read32 : read a 32-bit value split across two halfword registers (high 0x40002818, low 0x4000281C),
 *                     debouncing each register (read twice until two consecutive samples agree) and re-sampling the
 *                     low word if the high word changed between samples, then return (high << 16) | low.
 * 0x1919C/0x191AE bracket the register-pair writes (0x19220/0x19248) as a busy/lock bit. */
#include <stdint.h>

#define REG_STATUS ((volatile uint16_t *)0x40002804u)
#define REG_HI     ((volatile uint16_t *)0x40002818u)
#define REG_LO     ((volatile uint16_t *)0x4000281Cu)

/* 0x1919C */
void lock_1919c(void) {
    *REG_STATUS = (uint16_t)(*REG_STATUS | 0x10u);
}

/* 0x191AE */
void unlock_191ae(void) {
    *REG_STATUS = (uint16_t)(*REG_STATUS & (uint16_t)~0x10u);
}

/* read a stable value from one halfword register (two consecutive reads must agree) */
static uint16_t read_stable(volatile uint16_t *reg) {
    uint16_t a, b;
    do {
        a = *reg;
        b = *reg;
    } while (a != b);
    return b;
}

/* 0x191C6 */
uint32_t read32_191c6(void) {
    uint16_t h1 = read_stable(REG_HI);
    uint16_t lo = read_stable(REG_LO);
    uint16_t h2 = read_stable(REG_HI);
    if (h1 != h2)
        lo = read_stable(REG_LO);   /* high word rolled over: re-sample the low word */
    return ((uint32_t)h2 << 16) | lo;
}
