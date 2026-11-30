/* Readable C for original v4.1.60 0x109C4..0x109FE and 0x10A00..0x10A14 (image base 0x8000): two minimal packet
 * taggers that set a header byte and send, gated by a flag (and, for 0x109C4, a descriptor predicate).
 * Offline structural description only.
 *   0x109C4(pkt): r = 0x1083C(&0x105D0, pkt); if (r && [0x2000BFB8]) { pkt[3] = 2; 0x12A08(pkt); }
 *   0x10A00(pkt): if ([0x2000BFB8]) { pkt[6] = 8; 0x12A08(pkt); }  else return; */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)

typedef struct {
    uint32_t (*call_1083c)(void *pred, void *pkt);  /* 0x1083C */
    void (*send_12a08)(void *pkt);                  /* 0x12A08 */
    void *pred_105d0;                               /* &0x105D0 */
} pt_env_t;

/* 0x109C4 */
void pkt_tag3_send_109c4(const pt_env_t *e, uint8_t *pkt) {
    if (e->call_1083c(e->pred_105d0, pkt) == 0)
        return;
    if (*FLAG_BFB8 == 0)
        return;
    pkt[3] = 2;
    e->send_12a08(pkt);   /* tail call */
}

/* 0x10A00 */
void pkt_tag6_send_10a00(const pt_env_t *e, uint8_t *pkt) {
    if (*FLAG_BFB8 == 0)
        return;
    pkt[6] = 8;
    e->send_12a08(pkt);   /* tail call */
}
