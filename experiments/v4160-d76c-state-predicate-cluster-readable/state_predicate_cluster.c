/* Readable C for original v4.1.60 functions 0xD76C / 0xD7A4 / 0xD7B0 / 0xD7BC / 0xD7C8
 * (image base 0x8000). A 4-byte "all equal 2" predicate plus four state-enter setters that write the
 * state byte at 0x2000BF6E. Offline structural description only.
 *
 *   0xD76C(): return ([0x2000BF6A]==2 && [0x2000BF6C]==2 && [0x2000BF6B]==2 && [0x2000BF6D]==2)?1:0;
 *   0xD7A4(): [0x2000BF6E] = 20;
 *   0xD7B0(): [0x2000BF6E] = 21;
 *   0xD7BC(): [0x2000BF6E] = 22;
 *   0xD7C8(): [0x2000BF6E] = 23;
 */
#include <stdint.h>

extern uint8_t g_s6a, g_s6b, g_s6c, g_s6d;   /* [0x2000BF6A/6B/6C/6D] */
extern uint8_t g_state6e;                     /* [0x2000BF6E] */

uint32_t all_ready_d76c(void) {
    if (g_s6a != 2u) return 0;
    if (g_s6c != 2u) return 0;
    if (g_s6b != 2u) return 0;
    return (g_s6d == 2u) ? 1u : 0u;
}

void state_set_20_d7a4(void) { g_state6e = 20; }
void state_set_21_d7b0(void) { g_state6e = 21; }
void state_set_22_d7bc(void) { g_state6e = 22; }
void state_set_23_d7c8(void) { g_state6e = 23; }
