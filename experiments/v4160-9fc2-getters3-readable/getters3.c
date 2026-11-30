/* Readable C for original v4.1.60 trivial getters 0x09FC2 / 0x0ABF2 / 0x0ABFC (image base 0x8000). Small read
 * accessors used as boundaries by the connection/interval handlers (e.g. 0x9FC2/0xABF2 in 0x171DE). Offline structural
 * description only.
 *   0x9FC2(): return gp[172];
 *   0xABF2(): return [0x2000BEE0];
 *   0xABFC(): return ([0x2000C268].halfword >> 8) & 1;   // bit 8 of a 16-bit status word */
#include <stdint.h>

extern volatile uint8_t gp[];

uint32_t get_gp172_09fc2(void) { return gp[172]; }
uint32_t get_bee0_0abf2(void) { return *(volatile uint8_t *)0x2000BEE0u; }
uint32_t get_bit8_0abfc(void) { return (*(volatile uint16_t *)0x2000C268u >> 8) & 1u; }
