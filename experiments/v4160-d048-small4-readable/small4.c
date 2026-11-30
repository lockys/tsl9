/* Readable C for original v4.1.60 0xD048..0xD1B2 (image base 0x8000): small accessors/loaders. Offline structural description only.
 * RAM: BF38..BF3B `rec[4]`, BF44 `m44`, BF45 `m45`, BF48 `blk`, GP+232..235 `track[4]`. */
#include <stdint.h>

typedef struct {
    uint32_t (*metric)(void);                                      /* 0x10402 */
    void     (*r10022)(uint32_t a, uint32_t b);                     /* 0x10022 tail */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
    void     (*changed)(void);                                      /* 0x13C4E tail */
} s4_env_t;

uint32_t get_m45(const uint8_t *p) { return p[1]; }                  /* 0xD048: BF45 */
uint32_t get_m44(const uint8_t *p) { return p[0]; }                  /* 0xD052: BF44 */

/* 0xD05C */
void rec_set(uint8_t *rec, uint32_t a0, uint32_t a1, uint32_t a2) {
    rec[0] = 1; rec[1] = (uint8_t)a0; rec[2] = (uint8_t)(0u - a2); rec[3] = (uint8_t)a1;
}

/* 0xD07C: m44 = BF44 (current), alt = GP+354, rec word = u32 @BF38. */
void request_word(const s4_env_t *e, const uint8_t *m44, uint32_t alt, uint32_t *recword, uint32_t x) {
    if (*m44 == (uint8_t)x) return;
    if (e->metric() > 8u) return;
    if (alt) { e->r10022(x, 0); return; }
    if (x == 2u) *recword = 0x01000201u;
    else if (x == 4u) *recword = 0x01000401u;
    else if (x == 1u) *recword = 0x01000501u;
}
/* 0xD0EE */
void rec_clear(const s4_env_t *e, void *rec) { e->fill(rec, 0, 16); }

/* 0xD104 / 0xD14A: copy four frame bytes into the tracker; signal a change when different. */
static void track(const s4_env_t *e, uint8_t t[4], uint32_t a, uint32_t b, uint32_t c, uint32_t d) {
    if (t[0] == a && t[1] == b && t[2] == c && t[3] == d) return;
    t[0] = (uint8_t)a; t[1] = (uint8_t)b; t[2] = (uint8_t)c; t[3] = (uint8_t)d;
    e->changed();
}
void track_a(const s4_env_t *e, uint8_t t[4], const uint8_t *m) { track(e, t, m[3], m[4], m[5], m[6]); }
void track_b(const s4_env_t *e, uint8_t t[4], const uint8_t *m) { track(e, t, m[3], m[5], m[7], m[9]); }
uint8_t *addr_track(uint8_t *gp) { return gp + 232; }                 /* 0xD190 */
void track_clear(const s4_env_t *e, uint8_t *gp) { e->fill(gp + 232, 0, 4); }   /* 0xD196 */
uint8_t *addr_blk(uint8_t *bf44) { return bf44 + 4; }                 /* 0xD1A8: BF48 */
