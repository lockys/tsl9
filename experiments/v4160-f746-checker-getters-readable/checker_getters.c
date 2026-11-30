/* Readable C for original v4.1.60 characteristic-field checker getters 0xF746 / 0xF78C / 0xF7D2
 * (image base 0x8000). Each returns one field-state byte from the 0x2000BF9B..0x2000BFA4 block that
 * the periodic task 0xE0BA polls. Offline structural description only.
 *
 *   0xF746(): return (uint8)[0x2000BFA4];
 *   0xF78C(): return (uint8)[0x2000BF9C];
 *   0xF7D2(): return (uint8)[0x2000BF9B];
 */
#include <stdint.h>

extern uint8_t g_bfa4, g_bf9c, g_bf9b;

uint32_t checker_f746(void) { return g_bfa4; }
uint32_t checker_f78c(void) { return g_bf9c; }
uint32_t checker_f7d2(void) { return g_bf9b; }
