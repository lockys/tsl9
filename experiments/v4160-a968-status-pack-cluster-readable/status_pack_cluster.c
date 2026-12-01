/* Readable C for original v4.1.60 functions 0xA968, 0xA976 and 0xA9BC (image base 0x8000).
 * Offline structural description only. These are leaf status getters/packers that read a
 * contiguous status block at 0x2000BED1..0x2000BEDB.
 *
 *   0xA968(): return ([0x2000BED1] != 0);                 // boolean presence flag
 *
 *   0xA976(): pack four status bytes into one byte:
 *     f0=[0x2000BED8]; f1=[0x2000BED9]; f2=[0x2000BEDA]; f3=[0x2000BEDB];
 *     r  = (f1 == 1 || f1 == 2) ? 1 : 0;                  // bit0: f1 in {1,2}
 *     r |= (f0 << 1);                                     // f0 shifted into bit1+
 *     r |= (f2 << 3);                                     // f2 shifted into bit3+
 *     r |= (f0 != 0) ? 4 : (f3 << 2);                     // bit2 group: f0-present vs f3
 *     return r & 0xFF;
 *
 *   0xA9BC(): two-field classifier:
 *     return ([0x2000BED6] == 2 ? 1 : 0) | ([0x2000BED7] == 2 ? 2 : 0);
 */
#include <stdint.h>

extern uint8_t g_bed1;   /* [0x2000BED1] */
extern uint8_t g_bed6;   /* [0x2000BED6] */
extern uint8_t g_bed7;   /* [0x2000BED7] */
extern uint8_t g_bed8;   /* [0x2000BED8] f0 */
extern uint8_t g_bed9;   /* [0x2000BED9] f1 */
extern uint8_t g_beda;   /* [0x2000BEDA] f2 */
extern uint8_t g_bedb;   /* [0x2000BEDB] f3 */

uint32_t status_present_a968(void) {
    return g_bed1 != 0u;
}

uint32_t status_pack_a976(void) {
    uint32_t f0 = g_bed8;
    uint32_t f1 = g_bed9;
    uint32_t f2 = g_beda;
    uint32_t f3 = g_bedb;
    uint32_t r = ((f1 - 1u) < 2u) ? 1u : 0u;   /* f1 == 1 || f1 == 2 */
    r |= (f0 << 1);
    r |= (f2 << 3);
    r |= (f0 != 0u) ? 4u : (f3 << 2);
    return r & 0xFFu;
}

uint32_t status_two_field_a9bc(void) {
    uint32_t r = (g_bed6 == 2u) ? 1u : 0u;
    if (g_bed7 == 2u) r |= 2u;
    return r;
}
