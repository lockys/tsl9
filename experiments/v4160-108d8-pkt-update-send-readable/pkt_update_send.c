/* Readable C for original v4.1.60 0x108D8..0x10934 and 0x10936..0x10942 (image base 0x8000): update a packet header
 * and send it, gated by a descriptor predicate and a flag; plus a sibling entry using a different predicate.
 * Offline structural description only.
 *   0x108D8(pkt):
 *     r = 0x1083C(&0x1056E, pkt);            // run predicate 0x1056E (with the reschedule-on-busy wrapper)
 *     if (r == 0) return;
 *     if ([0x2000BFB8] == 0) return;         // subsystem disabled
 *     pkt[3] = 10;                           // frame type
 *     pkt[9] = (pkt[9] + 16) & 0xFF;         // advance the sequence field (step 16)
 *     pkt[10] = T2[pkt[9] >> 4];             // table (0x1A4E4) lookup by the high nibble
 *     0x12A08(pkt);                          // send (tail)
 *   0x10936(pkt): tail-call 0x1083C(&0x1059C, pkt);   // same wrapper with the other predicate */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)
#define T2 ((const uint8_t *)0x1A4E4u)

typedef struct {
    uint32_t (*call_1083c)(void *pred, void *pkt);  /* 0x1083C */
    void (*send_12a08)(void *pkt);                  /* 0x12A08 */
    void *pred_a_1056e;                             /* &0x1056E */
    void *pred_b_1059c;                             /* &0x1059C */
} pu_env_t;

/* 0x108D8 */
void pkt_update_send_108d8(const pu_env_t *e, uint8_t *pkt) {
    if (e->call_1083c(e->pred_a_1056e, pkt) == 0)
        return;
    if (*FLAG_BFB8 == 0)
        return;

    pkt[3] = 10;
    pkt[9] = (uint8_t)(pkt[9] + 16);
    pkt[10] = T2[pkt[9] >> 4];
    e->send_12a08(pkt);   /* tail call */
}

/* 0x10936 */
uint32_t pkt_check_b_10936(const pu_env_t *e, void *pkt) {
    return e->call_1083c(e->pred_b_1059c, pkt);   /* tail call */
}
