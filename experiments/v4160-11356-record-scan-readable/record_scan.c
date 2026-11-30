/* Readable C for original v4.1.60 0x11356..0x11440 (image base 0x8000): scans the 42-entry, 6-byte-stride record array
 * at *(gp+88) for records whose 32-bit key (rec[2..3] | rec[4..5]<<16) matches the target at ST+4 (ST = RAM
 * 0x2000BFC8). Behaviour depends on the state flag ST[1] and the argument `mode`:
 *   - If ST+4 (target) is 0, return immediately.
 *   - If ST[1] != 0: clear ST[1] and ST[24], run 0x10DCC; then if mode != 0 return, else tail send prov88(ST[0], 8, 32).
 *   - Else, for each matching record: if mode == 1, call 0x155D0(255); otherwise call 0x155D0(ST[10]?rec[1]:rec[0])
 *     and send prov88(ST[0], 16, 160).
 * prov88 is provider slot +88 (a send: id, channel, length). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*act_155d0)(uint32_t a0);                               /* 0x155D0 */
    void (*housekeep_10dcc)(void);                                /* 0x10DCC */
    void (*prov88)(uint32_t a0, uint32_t a1, uint32_t a2);            /* provider +88 (send) */
} rs_env_t;

typedef struct { uint8_t b0, b1; uint16_t pad; uint32_t target; uint8_t b8, b9, b10; } state_t;  /* 0x2000BFC8 */

void record_scan_11356(const rs_env_t *e, uint32_t mode, const uint8_t *recs, state_t *st, uint8_t *st24) {
    if (st->target == 0)
        return;

    if (st->b1 != 0) {
        st->b1 = 0;
        *st24 = 0;
        e->housekeep_10dcc();
        if (mode != 0)
            return;
        e->prov88(st->b0, 8, 32);
        return;
    }

    for (int off = 0; off < 252; off += 6) {
        const uint8_t *rec = recs + off;
        uint32_t key = (uint32_t)(rec[2] | (rec[3] << 8)) | ((uint32_t)(rec[4] | (rec[5] << 8)) << 16);
        if (key != st->target)
            continue;
        if (mode == 1) {
            e->act_155d0(255);
        } else {
            e->act_155d0(st->b10 ? rec[1] : rec[0]);
            e->prov88(st->b0, 16, 160);
        }
    }
}
