/* Readable C for original v4.1.60 0x1798A..0x179F8 (image base 0x8000): a record parse / notify dispatcher.
 * Given (mode, idx):
 *   - if idx > 35: return (out of range).
 *   - if mode != 0: gp[376] = (byte)idx; provider+88(gp[379], 2, 2); return.          // notify path
 *   - else (mode == 0): copy a 7-byte record from gp[100] + idx*7 into a local buffer (provider+76),
 *       field = (record.word[0] >> 10) & 63;
 *       if (field & 1) gp[367] = (record.word[1] >> 23) & 1;
 *       if (field & 2) gp[368] = (record.word[1] >> 23) & 1;
 *       0x1787C(&record);  return.                                                      // parse path
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);  /* provider +76 */
    void (*prov88)(uint32_t id, uint32_t a1, uint32_t a2);  /* provider +88 */
    void (*c1787c)(const void *rec);                        /* 0x1787C */
    const uint8_t *gp100;                                   /* base: *(uint8_t**)gp[100] record table */
    uint8_t *gp367;
    uint8_t *gp368;
    uint8_t *gp376;
    uint8_t gp379;
} rp_env_t;

void record_parse_1798a(const rp_env_t *e, uint32_t mode, uint32_t idx) {
    if (idx > 35)
        return;

    if (mode != 0) {
        *e->gp376 = (uint8_t)idx;
        e->prov88(e->gp379, 2, 2);
        return;
    }

    uint8_t rec[8];
    e->copy(rec, e->gp100 + idx * 7u, 7);

    uint32_t w0 = (uint32_t)rec[0] | ((uint32_t)rec[1] << 8) | ((uint32_t)rec[2] << 16) | ((uint32_t)rec[3] << 24);
    uint32_t w1 = (uint32_t)rec[4] | ((uint32_t)rec[5] << 8) | ((uint32_t)rec[6] << 16) | ((uint32_t)rec[7] << 24);
    uint32_t field = (w0 >> 10) & 63u;
    uint8_t bit = (uint8_t)((w1 >> 23) & 1u);

    if (field & 1u)
        *e->gp367 = bit;
    if (field & 2u)
        *e->gp368 = bit;

    e->c1787c(rec);
}
