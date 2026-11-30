/* Readable C for original v4.1.60 0xB3DA/0xB3E4/0xB3EE/0xB3F8 (image base 0x8000): the accessors that read the
 * last-known frame-field state maintained by the change-detection processors (0xB372/0xB390). Each simply returns a
 * stored value from RAM:
 *   0xB3DA -> *(uint16_t *)0x2000BEF6
 *   0xB3E4 -> *(uint8_t  *)0x2000BEF4   (the frame[8] watch byte)
 *   0xB3EE -> *(uint16_t *)0x2000BEFA   (the B watch halfword)
 *   0xB3F8 -> *(uint16_t *)0x2000BEF8   (the A watch halfword)
 * Offline structural description only. */
#include <stdint.h>

uint16_t state_get_bef6(void) { return *(const volatile uint16_t *)0x2000BEF6u; }
uint8_t  state_get_bef4(void) { return *(const volatile uint8_t  *)0x2000BEF4u; }
uint16_t state_get_befa(void) { return *(const volatile uint16_t *)0x2000BEFAu; }
uint16_t state_get_bef8(void) { return *(const volatile uint16_t *)0x2000BEF8u; }
