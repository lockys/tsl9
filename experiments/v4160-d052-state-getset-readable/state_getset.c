/* Readable C for original v4.1.60 0x0D052..0x0D05A and 0x0D05C..0x0D07A (image base 0x8000): a state getter and a
 * command-record setter. Offline structural description only.
 *   0xD052()          : return [0x2000BF44];           // device state byte (compared to 4 by 0x1040E)
 *   0xD05C(a0, a1, a2): record @0x2000BF38 = { 1, (uint8)a0, (uint8)(-a2), (uint8)a1 };   // 4-byte command record */
#include <stdint.h>

#define STATE_BYTE ((volatile uint8_t *)0x2000BF44u)
#define CMD_RECORD ((volatile uint8_t *)0x2000BF38u)

uint32_t get_state_0d052(void) {
    return *STATE_BYTE;
}

void set_cmd_record_0d05c(uint32_t a0, uint32_t a1, uint32_t a2) {
    CMD_RECORD[0] = 1;
    CMD_RECORD[1] = (uint8_t)a0;
    CMD_RECORD[2] = (uint8_t)(-(int32_t)a2);   /* negated */
    CMD_RECORD[3] = (uint8_t)a1;
}
