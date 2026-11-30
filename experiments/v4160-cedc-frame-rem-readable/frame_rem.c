/* Readable C for original v4.1.60 0xCEDC..0xD048 (image base 0x8000): two frame updaters. Offline structural description only.
 * RAM: BF38 `active`, BF39 `idx`, BF3A `step`, BF3B `count`; BF44 `m44`, BF45 `m45`; GP+228 `g228`. ROM table @0x1A078. */
#include <stdint.h>

typedef struct {
    void (*send)(const uint8_t *f);                                 /* 0x12A08 tail */
    void (*changed)(void);                                          /* 0x13C4E */
    void (*e220)(uint32_t a, uint32_t b, uint32_t c);               /* 0xE220 */
    void (*hold_step)(uint32_t v);                                  /* 0xA00C */
    void (*set_p0)(void);                                           /* 0xCC54 */
    void (*bce0)(void);                                             /* 0xBCE0 */
    void (*f9ec)(void);                                             /* 0xF9EC */
} fr_env_t;

typedef struct { uint8_t active, idx, step, count; } fr_rec_t;

/* 0xCEDC */
void rec_to_frame(const fr_env_t *e, fr_rec_t *r, const uint8_t *rom_1a078, uint8_t *m) {
    if (!r->active) return;
    uint32_t a4 = r->step, a5 = m[4];
    if (a4 != 255u) {
        r->step = (uint8_t)((a4 + 1u) % 3u);
        if (a4 != 0u) { a4 = 0; goto set_hi; }
    }
    /* cefa: take a4 from idx, count down */
    a4 = r->idx;
    r->count = (uint8_t)(r->count - 1u);
    if (!r->count) r->active = 0;
    if (a4 == 5u) {
        m[5] = (uint8_t)((m[5] & ~3u) | 1u);
        m[4] = (uint8_t)(a5 & 0x8Fu);
        goto cf3a;
    }
set_hi:
    m[4] = (uint8_t)((a5 & 0x8Fu) | ((a4 & 7u) << 4));
cf3a:
    {
        uint32_t nib = (m[4] + 1u) & 15u;
        m[4] = (uint8_t)((m[4] & ~15u) | nib);
        m[3] = rom_1a078[(a4 << 4) + nib];
        e->send(m);
    }
}

/* 0xCF96: m44/m45 are BF44/BF45, g228 = GP+228. */
void frame_to_state(const fr_env_t *e, uint8_t *m44, uint8_t *m45, uint8_t *g228, const uint8_t *m) {
    uint32_t a0 = m[5] >> 5;
    if (*m44 != a0) {
        *m44 = (uint8_t)a0;
        if ((uint8_t)(*g228 - 1u) > 3u) { if (a0 == 1u) { e->set_p0(); e->bce0(); } }
        else if ((uint8_t)(a0 - 1u) <= 3u) e->e220(a0 + 62u, 1, 0);
        *g228 = *m44;
        e->changed();
    }
    e->hold_step(m[7]);
    if (*m45 == m[7]) return;
    *m45 = m[7];
    if (*m44 == 4u) e->f9ec();
    e->changed();
}
