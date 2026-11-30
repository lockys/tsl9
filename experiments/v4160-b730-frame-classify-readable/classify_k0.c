/* Readable C for original v4.1.60 0xB730..0xB9CE (image base 0x8000): the "k == 0" half of a frame classifier
 * (msg[3] & 3 selects the half; the "k == 1" half at 0xB9CE is reconstructed separately).
 * Offline structural description only. It updates a few tracked slots through 0xECA8 and stores a small result code
 * in GP+200 (19..30, 35..42, 55, 56, 15), derived from the first non-zero 2-bit field it finds.
 * RAM: 0x2000BEFC `last_bit`, 0x2000BEFD `toggle`, GP+357 kind. */
#include <stdint.h>

typedef struct {
    void     (*r_d53c)(void);                                       /* 0xD53C */
    void     (*update)(uint8_t *slot, uint32_t val, uint32_t id_a, uint32_t id_b, uint32_t two, uint32_t one); /* 0xECA8 */
    void     (*r_eda6)(uint32_t v);                                 /* 0xEDA6 */
    uint32_t (*probe)(void);                                        /* 0xD052 */
} cl_env_t;

/* Returns the value left in GP+200 (0 when the pass leaves it cleared). gp = GP base (slots at GP+201..205). */
uint32_t classify_k0(const cl_env_t *e, const uint8_t *m, uint32_t kind, uint8_t *last_bit, uint8_t *toggle, uint8_t *gp) {
    uint32_t b = (m[3] >> 4) & 1u;
    if (*last_bit != b) { *last_bit = (uint8_t)b; e->r_d53c(); }
    e->update(gp + 201, m[9] & 3u, 118, 119, 2, 1);
    e->update(gp + 202, (m[9] >> 4) & 3u, 132, 133, 2, 1);
    e->update(gp + 203, m[10] >> 6, 134, 135, 2, 1);
    e->update(gp + 204, (m[9] >> 2) & 3u, 126, 127, 2, 1);
    uint32_t t = m[10] & 3u, c9 = m[9] & 192u, c10 = m[10] & 12u, sel;
    if (t == 1u && c9 == 64u) sel = c10 == 4u ? 1u : (c10 == 8u ? 2u : 0u);
    else if (t == 2u) sel = 2;
    else sel = (c9 == 128u || c10 == 8u) ? 2u : 0u;
    e->update(gp + 205, sel, 130, 131, 2, 1);
    e->r_eda6((m[3] >> 2) & 1u);
    uint32_t code = 0;
    if (m[3] & 8u) code = 55;
    else if (m[3] & 4u) code = 56;
    else {
        uint32_t a = m[7], c = m[8];
        if (a & 3u) code = 19; else if (a & 12u) code = 20; else if (c & 3u) code = 21; else if (c & 12u) code = 22;
        else if (a & 48u) code = 23; else if (a & 192u) code = 24; else if (c & 48u) code = 25; else if (c & 192u) code = 26;
    }
    if ((uint8_t)(kind - 7u) <= 1u) {
        if ((m[6] & 192u) != 128u) return code;
        if (e->probe() != 2u) *toggle ^= 1u;
        return 15;
    }
    uint32_t p = m[4], q = m[5], r = m[6];
    if ((p & 3u) == 2u) return 35;
    if ((p & 12u) == 8u) return 36;
    if ((p & 48u) == 32u) return 37;
    if ((p & 192u) == 128u) return 38;
    if ((q & 3u) == 2u) return 39;
    if ((q & 12u) == 8u) return 40;
    if ((q & 48u) == 32u) return 41;
    if ((q & 192u) == 128u) return 42;
    if ((r & 192u) == 128u) return 27;
    if ((r & 48u) == 32u) return 28;
    if ((r & 12u) == 8u) return 29;
    if ((r & 3u) == 2u) return 30;
    return code;
}
