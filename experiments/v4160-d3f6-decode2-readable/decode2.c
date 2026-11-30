/* Readable C for original v4.1.60 0xD3F6..0xD578 (image base 0x8000): frame field decoders (11/12-bit averages) and small helpers.
 * Offline structural description only. RAM: BF60 `w60` (u16), BF62 `w62` (u16), BF64 `b64`, BF66 `w66` (u16), BF5C (12-byte block). */
#include <stdint.h>

typedef struct {
    void     (*changed)(void);                                      /* 0x13C4E tail */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
    uint32_t (*probe)(void);                                        /* 0xD052 */
    void     (*rec_set)(uint32_t a0, uint32_t a1, uint32_t a2);     /* 0xD05C tail */
    void     (*r10022)(uint32_t a, uint32_t b);                     /* 0x10022 tail */
    uint32_t (*get_w0)(void);                                       /* 0xBCEC */
    void     (*e220)(uint32_t a, uint32_t b, uint32_t c);           /* 0xE220 tail */
} d2_env_t;

typedef struct { uint16_t w60, w62; uint8_t b64; uint16_t w66; } d2_t;

/* 0xD3F6 */
void avg_decode(const d2_env_t *e, d2_t *s, const uint8_t *m) {
    uint32_t k = m[3] & 3u, v;
    if (k == 0u) {
        v = ((uint32_t)m[5] + m[6]) >> 1;
        if (s->w62 == v) return;
        s->w62 = (uint16_t)v;
    } else if (k == 1u) {
        uint32_t a = ((uint32_t)(m[6] & 15u) << 8) | m[5];
        uint32_t b = ((uint32_t)(m[4] & 63u) << 6) | (m[3] >> 2);
        v = (a + b) >> 1;
        if (s->w60 == v) return;
        s->w60 = (uint16_t)v;
    } else return;
    e->changed();
}
uint32_t get_w60(const d2_t *s) { return s->w60; }       /* 0xD468 */
uint32_t get_w62(const d2_t *s) { return s->w62; }       /* 0xD472 */

/* 0xD47C */
void pair_decode(const d2_env_t *e, d2_t *s, const uint8_t *m) {
    uint32_t a5 = (m[8] != 255u) ? (m[9] & 127u) : (uint32_t)((m[5] >> 4) | ((m[6] & 7u) << 4));
    uint32_t a4 = ((uint32_t)(m[4] & 3u) << 8) | m[3];
    if (s->b64 == a5 && s->w66 == a4) return;
    s->b64 = (uint8_t)a5; s->w66 = (uint16_t)a4;
    e->changed();
}
uint32_t get_b64(const d2_t *s) { return s->b64; }       /* 0xD4E0 */
uint32_t get_w66(const d2_t *s) { return s->w66; }       /* 0xD4EA */
void clear12(const d2_env_t *e, void *bf5c) { e->fill(bf5c, 0, 12); }   /* 0xD4F4 */

/* 0xD50A */
void request_once(const d2_env_t *e, uint32_t alt) {
    uint32_t r = e->probe();
    if (r != 1u) return;
    if (!alt) { e->rec_set(5, 10, 1); return; }
    e->r10022(1, 1);
}
/* 0xD53C */
void state_report(const d2_env_t *e, uint8_t *g240, uint8_t *g241) {
    uint32_t w0 = e->get_w0();
    if (*g240) { if (!w0) return; *g241 = 1; e->e220(76, 1, 0); }
    else { if (w0) return; *g241 = 0; e->e220(77, 1, 0); }
}
