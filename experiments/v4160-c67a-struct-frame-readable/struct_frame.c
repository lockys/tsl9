/* Readable C for original v4.1.60 0xC67A..0xC7E8 (image base 0x8000): a 7-byte request record at GP+220 that is written
 * into a 12-byte frame, plus clear/copy helpers. Offline structural description only.
 * Record words: w0 = u32 @GP+220, w1 = u32 @GP+224 (bytes 0..6 are meaningful). RAM: 0x2000BF18 (12 bytes), GP+208 (8 bytes),
 * frame buffer 0x2000C290, flag byte 0x2000BF26. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);                /* *(0x40048) */
    void (*copy)(void *dst, const void *src, uint32_t n);           /* *(0x4004C) */
    void (*send)(const uint8_t *f);                                 /* 0x12A08 */
    void (*r_faf8)(void);                                           /* 0xFAF8 */
    void (*read_rec)(uint32_t dir, uint32_t idx, uint8_t *buf);     /* 0x82A8 */
} sf_env_t;

/* 0xC67A */
void clear_pair(const sf_env_t *e, void *bf18, void *gp208) { e->fill(bf18, 0, 12); e->fill(gp208, 0, 8); }

/* 0xC6A8: apply the record to frame f (when w0 bit 9 is set) and send it when frame[2] != 0. */
void record_apply(const sf_env_t *e, uint32_t w0, uint32_t w1, uint8_t *f) {
    if (!((w0 >> 9) & 1u)) return;
    int a3 = 0;
    if ((w0 >> 10) & 63u) {
        uint32_t v = ((w1 & 255u) << 16) | (w0 >> 16);
        f[4] = (uint8_t)v; f[5] = (uint8_t)(v >> 8); f[6] = (uint8_t)(v >> 16);
        a3 = 1;
    }
    uint32_t val = (w1 >> 8) & 31u;
    if (!val) { if (!a3) return; }
    else {
        uint32_t lo;
        if (val <= 10u) { lo = ((f[7] & 127u) + val * 10u) & 255u; if (lo > 100u) lo = 100u; }
        else if (val <= 20u) lo = (val - 10u) * 10u;
        else lo = 0;
        f[7] = (uint8_t)((lo & 127u) | (f[7] & 128u));
    }
    if (!f[2]) return;
    f[8] = (uint8_t)((f[8] & ~3u) | ((w1 >> 13) & 3u));
    e->send(f);
}

/* 0xC776: copy a 7-byte record to GP+220, then apply it to the frame buffer. */
void record_set(const sf_env_t *e, uint8_t *gp220, const uint8_t *src, uint32_t *w0, uint32_t *w1, uint8_t *frame) {
    e->copy(gp220, src, 7);
    record_apply(e, *w0, *w1, frame);
}
/* 0xC798 */
void record_clear(const sf_env_t *e, uint8_t *gp220) { e->fill(gp220, 0, 7); }

/* 0xC7AA */
void flag_set(const sf_env_t *e, uint8_t *flag, uint32_t v, uint32_t cfg1, uint8_t rec_buf[12]) {
    *flag = (uint8_t)v;
    if (v) return;
    e->r_faf8();
    if (!(cfg1 & 4u)) return;
    e->read_rec(1, 8, rec_buf);
    if (rec_buf[2]) e->send(rec_buf);
}
