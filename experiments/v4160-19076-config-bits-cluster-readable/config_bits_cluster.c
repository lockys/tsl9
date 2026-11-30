/* Readable C for original v4.1.60 config-register bit helpers near 0x19076 (image base 0x8000): five small routines
 * that set/clear fields in the config registers of peripherals at MMIO 0x40007000 and 0x40021000. All are called by
 * the subsystem init 0x19B56. Offline structural description only (neutral register access).
 *   0x19076  [0x40007000] bit 8 (0x100)   = flag ? set : clear
 *   0x1909E  [0x40021020].byte            = (sel==1)?1 : (sel==4)?5 : 0   (written as a byte)
 *   0x190C6  [0x40021024] bit 0 (0x1)     = flag ? set : clear
 *   0x190DA  [0x40021020] |= bits         (OR a 32-bit mask in)
 *   0x190E6  [0x40021020] bit 15 (0x8000) = (a0 != 0) ? set : clear
 */
#include <stdint.h>

#define R_7000  ((volatile uint32_t *)0x40007000u)
#define R_21020 ((volatile uint32_t *)0x40021020u)
#define R_21020B ((volatile uint8_t *)0x40021020u)
#define R_21024 ((volatile uint32_t *)0x40021024u)

/* 0x19076 */
void cfg_bit8_19076(uint32_t flag) {
    if (flag)
        *R_7000 |= 0x100u;
    else
        *R_7000 &= ~0x100u;
}

/* 0x1909E */
void cfg_mode_1909e(uint32_t sel) {
    *R_21020B = 0;                 /* clear first (the firmware writes 0 twice) */
    if (sel == 1)
        *R_21020B = 1;
    else if (sel == 4)
        *R_21020B = 5;
}

/* 0x190C6 */
void cfg_bit0_190c6(uint32_t flag) {
    if (flag)
        *R_21024 |= 1u;
    else
        *R_21024 &= ~1u;
}

/* 0x190DA */
void cfg_or_190da(uint32_t bits) {
    *R_21020 |= bits;
}

/* 0x190E6 */
void cfg_bit15_190e6(uint32_t flag) {
    if (flag != 0)
        *R_21020 |= 0x8000u;
    else
        *R_21020 &= ~0x8000u;
}
