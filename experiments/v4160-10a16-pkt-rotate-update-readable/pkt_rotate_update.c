/* Readable C for original v4.1.60 0x10A16..0x10AC4 (image base 0x8000): a rotating packet updater with a three-way
 * table lookup. Gated by the 0x105EC predicate and a flag, it rotates a sub-index, sets a fixed byte, then — depending
 * on a second flag and the current pkt[6..7] field — sets the type byte from one of three tables and (in two of the
 * three cases) rewrites the pkt[6..7] field and clears pkt[8..10]. Offline structural description only.
 *   r = 0x1083C(&0x105EC, pkt); if (r == 0 || [0x2000BFB8] == 0) return;
 *   idx = (pkt[4] + 1) % 15;  pkt[5] = 48;  pkt[4] = idx;
 *   if      ([0x2000BFC4] != 0)        { pkt[3] = T1[idx]; store_le16(pkt+6, 0x2E2B); pkt[8]=pkt[9]=pkt[10]=0; }
 *   else if ( le16(pkt+6) == 0 )       { pkt[3] = T2[idx]; }
 *   else                               { pkt[3] = T3[idx]; store_le16(pkt+6, 0x595D); pkt[8]=pkt[9]=pkt[10]=0; }
 *   0x12A08(pkt);
 * T1=0x1A518, T2=0x1A528, T3=0x1A538 are firmware byte tables. */
#include <stdint.h>

#define FLAG_BFB8  ((volatile uint8_t *)0x2000BFB8u)
#define FLAG_BFC4  ((volatile uint8_t *)0x2000BFC4u)
#define T1 ((const uint8_t *)0x1A518u)
#define T2 ((const uint8_t *)0x1A528u)
#define T3 ((const uint8_t *)0x1A538u)

typedef struct {
    uint32_t (*call_1083c)(void *pred, void *pkt);  /* 0x1083C */
    void (*send_12a08)(void *pkt);                  /* 0x12A08 */
    void *pred_105ec;                               /* &0x105EC */
} pr_env_t;

void pkt_rotate_update_10a16(const pr_env_t *e, uint8_t *pkt) {
    if (e->call_1083c(e->pred_105ec, pkt) == 0)
        return;
    if (*FLAG_BFB8 == 0)
        return;

    uint8_t idx = (uint8_t)((pkt[4] + 1) % 15);
    pkt[5] = 48;
    pkt[4] = idx;

    if (*FLAG_BFC4 != 0) {
        pkt[3] = T1[idx];
        pkt[6] = 0x2B; pkt[7] = 0x2E;   /* 0x2E2B little-endian */
        pkt[8] = pkt[9] = pkt[10] = 0;
    } else if ((pkt[6] | (pkt[7] << 8)) == 0) {
        pkt[3] = T2[idx];
    } else {
        pkt[3] = T3[idx];
        pkt[6] = 0x5D; pkt[7] = 0x59;   /* 0x595D little-endian */
        pkt[8] = pkt[9] = pkt[10] = 0;
    }

    e->send_12a08(pkt);   /* tail call */
}
