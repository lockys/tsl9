/* Readable C for original v4.1.60 functions 0xBCEC / 0xBCF6 / 0xBD00 / 0xD53C (image base 0x8000).
 * Offline structural description only.
 *
 *   0xBCEC() : return (uint8)[0x2000BEFC];
 *   0xBCF6() : return (uint8)[0x2000BEFD];
 *   0xBD00(v): [0x2000BEFD] = (uint8)v;
 *
 *   0xD53C(): reconcile a reported state with the desired flag gp[240] and notify on agreement.
 *     s = query_bcec();                       // current reported state (0x2000BEFC)
 *     if (gp[240] != 0) {
 *         if (s != 0) { gp[241] = 1; tail notify_e220(76, 1, 0); }
 *     } else {
 *         if (s == 0) { gp[241] = 0; tail notify_e220(77, 1, 0); }
 *     }
 *     // otherwise: return (mismatch)
 */
#include <stdint.h>

extern uint8_t g_stBEFC;   /* [0x2000BEFC] */
extern uint8_t g_stBEFD;   /* [0x2000BEFD] */
extern uint8_t g240, g241; /* gp[240], gp[241] */

extern uint32_t query_bcec(void);                                   /* 0xBCEC (reads 0x2000BEFC) */
extern void     notify_e220(uint32_t code, uint32_t a, uint32_t b); /* 0xE220 */

uint32_t get_befc_bcec(void) { return g_stBEFC; }
uint32_t get_befd_bcf6(void) { return g_stBEFD; }
void     set_befd_bd00(uint32_t v) { g_stBEFD = (uint8_t)v; }

void state_reconcile_d53c(void) {
    uint32_t s = query_bcec();
    if (g240 != 0) {
        if (s != 0) {
            g241 = 1;
            notify_e220(76, 1, 0);   /* tail */
        }
    } else {
        if (s == 0) {
            g241 = 0;
            notify_e220(77, 1, 0);   /* tail */
        }
    }
}
