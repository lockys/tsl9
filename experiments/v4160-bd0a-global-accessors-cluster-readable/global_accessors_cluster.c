/* Readable C for original v4.1.60 functions 0xBD0A / 0xBD3A / 0xBD46 / 0xBD50 / 0xBD5A / 0xBD64
 * (image base 0x8000). Accessors for the command-state globals around 0x2000BF0C, plus a conditional
 * command-issue helper. Offline structural description only.
 *
 *   0xBD3A(): [0x2000BF0D] = 12;
 *   0xBD46(): return &[0x2000BF11];
 *   0xBD50(): return &[0x2000BF10];
 *   0xBD5A(v): [0x2000BF13] = (uint8)v;
 *   0xBD64(): return (uint8)[0x2000BF13];
 *   0xBD0A(v): if ([0x2000BEFD] == v) return;
 *             r = sub_d052();
 *             if (r == 2) return;
 *             sub_171de(r);
 *             [0x2000BF0C] = 15;          // latch command 15
 */
#include <stdint.h>

extern uint8_t g_befd;      /* [0x2000BEFD] */
extern uint8_t g_bf0c;      /* [0x2000BF0C] command latch */
extern uint8_t g_bf0d;      /* [0x2000BF0D] */
extern uint8_t g_bf10;      /* [0x2000BF10] */
extern uint8_t g_bf11;      /* [0x2000BF11] */
extern uint8_t g_bf13;      /* [0x2000BF13] */

extern uint32_t sub_d052(void);     /* 0xD052 */
extern void     sub_171de(uint32_t a);  /* 0x171DE */

void     set_bf0d_12_bd3a(void) { g_bf0d = 12; }
uint8_t *get_bf11_ptr_bd46(void) { return &g_bf11; }
uint8_t *get_bf10_ptr_bd50(void) { return &g_bf10; }
void     set_bf13_bd5a(uint32_t v) { g_bf13 = (uint8_t)v; }
uint32_t get_bf13_bd64(void) { return g_bf13; }

void cond_command_bd0a(uint32_t v) {
    if (g_befd == (uint8_t)v) {
        return;
    }
    uint32_t r = sub_d052();
    if (r == 2) {
        return;
    }
    sub_171de(r);
    g_bf0c = 15;
}
