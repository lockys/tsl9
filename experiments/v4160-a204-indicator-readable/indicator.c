/* Readable C for original v4.1.60 0xA204..0xA38E (image base 0x8000): an indicator/pattern state machine and helpers.
 * Offline structural description only. GP bytes: 172 out_flag, 174 pending, 175 armed, 176 index, 178 phase, 179 hold,
 * 180 mode (0..3). cfg = block at *(GP+84). The pattern code passed to 0xB6EA is one of 1, 3, 9, 10, 11, 12. */
#include <stdint.h>

typedef struct {
    void     (*show)(uint32_t code);                                /* 0xB6EA tail */
    void     (*alt_show)(uint32_t a, uint32_t b, uint32_t c);       /* 0xD05C tail (3,1,0) */
    uint32_t (*enabled)(void);                                      /* 0x8202 */
    uint32_t (*probe)(void);                                        /* *(0x40038) */
    uint32_t (*leaf_829e)(void);                                    /* 0x829E */
    uint32_t (*level)(void);                                        /* 0x81DE */
    uint32_t (*leaf_821e)(uint32_t idx);                            /* 0x821E */
    void     (*forward)(uint32_t v);                                /* 0x10816 tail */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
} ind_env_t;

typedef struct { uint8_t out_flag, pending, armed, index, phase, hold, mode; uint8_t cfg4, cfg9, cfg3; } ind_t;

/* 0xA204 */
void indicator_step(const ind_env_t *e, ind_t *s, uint32_t trigger) {
    if (s->out_flag) {
        if (!trigger || !e->enabled()) return;
        e->alt_show(3, 1, 0);
        return;
    }
    if (!trigger) {
        if (!s->hold) return;
        s->hold = (uint8_t)(s->hold - 1);
        if (s->hold) return;
        s->phase = (uint8_t)!s->phase;
    } else {
        if (s->hold) return;
        s->hold = (uint8_t)trigger;
        uint32_t m = s->cfg4 >> 6;
        if (m == 2) s->mode = (uint8_t)!s->mode;
        else if (m > 2) s->mode = 3;
        else s->mode = (uint8_t)m;              /* 0 or 1 */
        uint32_t k = s->cfg9 & 3u;
        if (k == 1) s->phase = 1;
        else if (k == 0) s->phase = 0;
        else if (k > 2) s->phase = (uint8_t)(e->probe() & 1u);
        /* k == 2: leave phase unchanged */
    }
    if (s->mode) {
        e->show(s->mode == 3 ? (s->phase ? 10u : 12u) : (s->phase ? 11u : 9u));
        return;
    }
    if (s->pending) return;
    e->show(s->phase ? 3u : 1u);
}

/* 0xA2EA */
void indicator_tick(const ind_env_t *e, ind_t *s) { indicator_step(e, s, 1); }

/* 0xA2EE: v = argument. */
void indicator_event(const ind_env_t *e, ind_t *s, uint32_t v) {
    if (e->leaf_829e() != 1) { e->forward(v); return; }
    uint32_t lvl = e->level();
    if (lvl & 1u) indicator_step(e, s, v);
    if (!(lvl & 2u)) return;
    if (!e->leaf_821e(2) || !v || (s->cfg3 & 15u) == 15u) return;
    s->index = (uint8_t)((s->index + 1u) & 3u);
    s->armed = 1;
    e->timer_start(0x9F74u, 0, v * 1000u, 0);
}

/* 0xA37C */
void indicator_clear(const ind_env_t *e, uint8_t *gp172) { e->fill(gp172, 0, 5); }
