/* Readable C for original v4.1.60 0x10944..0x109C2 (image base 0x8000): increment two big-endian 16-bit packet fields
 * and a byte, then send, gated by a descriptor predicate and a flag. Offline structural description only.
 *   r = 0x1083C(&0x105C4, pkt);            // run predicate 0x105C4 (type==4) via the busy-reschedule wrapper
 *   if (r == 0) return;
 *   if ([0x2000BFB8] == 0) return;         // subsystem disabled
 *   be16(pkt+4) += 200;                    // big-endian 16-bit field at pkt[4..5]
 *   be16(pkt+6) += 200;                    // big-endian 16-bit field at pkt[6..7]
 *   pkt[8] += 25;
 *   0x12A08(pkt);                          // send (tail)
 * The firmware byte-swaps around a little-endian store to keep the fields big-endian in the packet. */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)

typedef struct {
    uint32_t (*call_1083c)(void *pred, void *pkt);  /* 0x1083C */
    void (*send_12a08)(void *pkt);                  /* 0x12A08 */
    void *pred_105c4;                               /* &0x105C4 */
} pi_env_t;

static void be16_add(uint8_t *p, uint16_t add) {
    uint16_t v = (uint16_t)((p[0] << 8) | p[1]);
    v = (uint16_t)(v + add);
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)(v & 0xFF);
}

void pkt_increment_send_10944(const pi_env_t *e, uint8_t *pkt) {
    if (e->call_1083c(e->pred_105c4, pkt) == 0)
        return;
    if (*FLAG_BFB8 == 0)
        return;

    be16_add(pkt + 4, 200);
    be16_add(pkt + 6, 200);
    pkt[8] = (uint8_t)(pkt[8] + 25);
    e->send_12a08(pkt);   /* tail call */
}
