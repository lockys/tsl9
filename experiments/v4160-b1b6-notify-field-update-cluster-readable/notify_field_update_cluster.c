/* Readable C for original v4.1.60 functions 0xB1B6 and 0xB220 (image base 0x8000).
 * Offline structural description only.
 *
 * Both operate on the control byte [gp+198] whose bit7 is a "pending" marker and whose low
 * bits select a 3-state sub-field. 0xB1B6 consumes a pending update: it clears the marker,
 * stamps the selected code into record byte rec[3], bumps a sequence counter rec[9], writes a
 * checksum into rec[10], and forwards the record via 0x12A08. 0xB220 advances the sub-field
 * (mod 3), re-arms the pending marker, and kicks 0x9454(1).
 *
 *   0xED00(rec, 7) : checksum, 0x12A08(rec) : record forward (tail), 0x9454(code) : select
 *
 *   0xB1B6(rec):
 *     v = [gp+198];
 *     if (!(v & 0x80)) return;                    // no pending update
 *     nv = v & 0x7F;  [gp+198] = nv;
 *     if (nv <= 1)      rec[3] = (rec[3] & ~0x1C) | ((nv & 7) << 2);
 *     else if (nv == 2) rec[3] = (rec[3] & ~0x1C) | 0x18;
 *     rec[9] += 16;
 *     rec[10] = checksum_ed00(rec, 7);
 *     tail 0x12A08(rec);
 *
 *   0xB220():
 *     [gp+198] = ((([gp+198] & 0x7F) + 1) % 3) | 0x80;
 *     tail 0x9454(1);
 */
#include <stdint.h>

extern uint8_t  g_gp198;   /* [gp+198] */
extern uint32_t checksum_ed00(uint8_t *rec, uint32_t n);
extern void     record_forward_12a08(uint8_t *rec);
extern void     select_9454(uint32_t code);

void notify_field_update_b1b6(uint8_t *rec) {
    uint8_t v = g_gp198;
    if (!(v & 0x80u)) return;
    uint8_t nv = v & 0x7Fu;
    g_gp198 = nv;
    if (nv <= 1u) {
        rec[3] = (uint8_t)((rec[3] & ~0x1Cu) | ((nv & 7u) << 2));
    } else if (nv == 2u) {
        rec[3] = (uint8_t)((rec[3] & ~0x1Cu) | 0x18u);
    }
    rec[9] = (uint8_t)(rec[9] + 16u);
    rec[10] = (uint8_t)checksum_ed00(rec, 7u);
    record_forward_12a08(rec);
}

void notify_field_advance_b220(void) {
    g_gp198 = (uint8_t)(((((uint32_t)g_gp198 & 0x7Fu) + 1u) % 3u) | 0x80u);
    select_9454(1);
}
