/* Readable C for original v4.1.60 functions 0xB6EA and 0xB6F4 (image base 0x8000).
 * Command-latch helpers: the current command byte is latched at 0x2000BF0C. Offline structural
 * description only.
 *
 *   0xB6EA(cmd): [0x2000BF0C] = (uint8)cmd;     // latch only
 *   0xB6F4(cmd): if ((uint8)(cmd-1) > 17) return;    // valid commands are 1..18
 *                sub_171de(cmd);
 *                if (cmd <= 11 || cmd == 18) arm_conn_mode_timer_9fc8();
 *                [0x2000BF0C] = (uint8)cmd;
 */
#include <stdint.h>

#define CMD_LATCH ((volatile uint8_t *)0x2000BF0Cu)

extern void sub_171de(uint32_t cmd);              /* 0x171DE */
extern void arm_conn_mode_timer_9fc8(void);       /* 0x9FC8  */

void cmd_latch_b6ea(uint32_t cmd) {
    *CMD_LATCH = (uint8_t)cmd;
}

void cmd_process_b6f4(uint32_t cmd) {
    if ((uint8_t)(cmd - 1u) > 17u) {
        return;                      /* out of the valid 1..18 range */
    }
    sub_171de(cmd);
    if (cmd <= 11u || cmd == 18u) {
        arm_conn_mode_timer_9fc8();
    }
    *CMD_LATCH = (uint8_t)cmd;
}
