/* Readable C for original v4.1.60 functions 0xA476, 0xA4CC and 0xA4D8 (image base 0x8000).
 * Offline structural description only.
 *
 * 0xA476 classifies a code (only 1 or 2 are handled) against the current operating mode byte
 * [gp+357], routing to one of two downstream entries. The mode membership test uses the bit
 * mask constant 1630 (0x65E) -> modes {1,2,3,4,6,8,9}. 0xA4CC and 0xA4D8 are thin wrappers
 * that supply the code from [0x2000BED3] with flag 0 / 1.
 *
 *   0xB6F4(code)     : command latch (tail)
 *   0xCD58(a0, a1)   : notify-state entry (tail)
 *
 *   0xA476(code, flag):
 *     if (((code - 1) & 0xFF) > 1) return;             // code must be 1 or 2
 *     mode = [gp+357];
 *     in_set = (mode <= 10) && ((1630 >> mode) & 1);
 *     if (!in_set) {
 *         pick = flag ? (code == 1) : (code == 2);
 *         tail B6F4(6 + pick);                          // 6 or 7
 *     } else if (flag) {
 *         tail CD58((code == 2) ? 6 : 2, 4);
 *     } else {
 *         tail CD58((code == 2) ? 4 : 8, 4);
 *     }
 *
 *   0xA4CC(): tail A476([0x2000BED3], 0);
 *   0xA4D8(): [0x2000BED4] = 1; tail A476([0x2000BED3], 1);
 */
#include <stdint.h>

extern uint8_t g_mode165;   /* [gp+357] = [0x20004165] */
extern uint8_t g_bed3;      /* [0x2000BED3] code source */
extern uint8_t g_bed4;      /* [0x2000BED4] */
extern void latch_b6f4(uint32_t code);
extern void notify_cd58(uint32_t a0, uint32_t a1);

void code_classify_a476(uint32_t code, uint32_t flag) {
    if ((((code - 1u) & 0xFFu)) > 1u) return;
    uint32_t mode = g_mode165;
    int in_set = (mode <= 10u) && (((1630u >> mode) & 1u) != 0u);
    if (!in_set) {
        uint32_t pick = flag ? (code == 1u) : (code == 2u);
        latch_b6f4(6u + pick);
    } else if (flag) {
        notify_cd58((code == 2u) ? 6u : 2u, 4u);
    } else {
        notify_cd58((code == 2u) ? 4u : 8u, 4u);
    }
}

void code_classify_flag0_a4cc(void) {
    code_classify_a476(g_bed3, 0);
}

void code_classify_flag1_a4d8(void) {
    g_bed4 = 1u;
    code_classify_a476(g_bed3, 1);
}
