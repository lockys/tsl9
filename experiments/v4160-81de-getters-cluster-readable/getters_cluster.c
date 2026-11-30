/* Readable C for original v4.1.60 trivial getters 0x081DE / 0x081EE / 0x081F8 / 0x08202 (image base 0x8000). These are
 * the small read accessors used as boundaries by the command/connection handlers. Offline structural description only.
 *   0x81DE(): return ((*(gp+84))[5] & 3) + 1;   // a 2-bit field of the connection struct, +1 (range 1..4)
 *   0x81EE(): return [0x2000BED5];
 *   0x81F8(): return [0x2000BEEA];
 *   0x8202(): return [0x2000BEE1]; */
#include <stdint.h>

uint32_t conn_field_81de(const uint8_t *st) {   /* st = *(gp+84) */
    return (st[5] & 3u) + 1u;
}

uint32_t get_bed5_81ee(void) { return *(volatile uint8_t *)0x2000BED5u; }
uint32_t get_beea_81f8(void) { return *(volatile uint8_t *)0x2000BEEAu; }
uint32_t get_bee1_8202(void) { return *(volatile uint8_t *)0x2000BEE1u; }
