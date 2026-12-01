/* Readable C for original v4.1.60 functions 0xAAD8, 0xAAE2, 0xAAF2 and 0xAB02
 * (image base 0x8000). Offline structural description only.
 *
 * Small flag-clear / notify leaf handlers. 0x167A6 is the event-dispatch entry taking an
 * event code in a0; 0xB6F4 is the command-latch entry taking a code in a0.
 *
 *   0xAAD8(): [0x2000BEE2] = 0;                       // pure flag clear
 *   0xAAE2(): [0x2000BEE6] = 0; tail 0x167A6(156);    // clear + dispatch event 156
 *   0xAAF2(): [0x2000BEE4] = 0; tail 0x167A6(154);    // clear + dispatch event 154
 *   0xAB02(): tail 0xB6F4(13);                        // latch command 13
 */
#include <stdint.h>

extern uint8_t g_bee2;   /* [0x2000BEE2] */
extern uint8_t g_bee4;   /* [0x2000BEE4] */
extern uint8_t g_bee6;   /* [0x2000BEE6] */
extern void dispatch_167a6(uint32_t code);
extern void latch_b6f4(uint32_t code);

void flag_clear_aad8(void) {
    g_bee2 = 0;
}

void flag_clear_notify_aae2(void) {
    g_bee6 = 0;
    dispatch_167a6(156);
}

void flag_clear_notify_aaf2(void) {
    g_bee4 = 0;
    dispatch_167a6(154);
}

void latch_cmd_ab02(void) {
    latch_b6f4(13);
}
