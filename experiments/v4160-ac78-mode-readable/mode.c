/* Readable C for original v4.1.60 0xAC78..0xAE0E (image base 0x8000): a mode-request dispatcher and a mode setter.
 * Offline structural description only. T block @0x2000BEE0: +0 lock, +1 mode, +2 timer_flag. GP+357 kind, GP+373 mirrors T+1. */
#include <stdint.h>

typedef struct {
    uint32_t (*probe)(void);                                      /* 0xD052 */
    uint32_t (*enabled)(void);                                    /* 0x8202 */
    void     (*stop)(void);                                       /* 0xA664 (tail in dispatch) */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*timer_cancel)(uint32_t cb);                        /* 0x90B0 */
    void     (*request)(uint32_t x);                              /* 0xAC0A */
    uint32_t (*metric)(void);                                     /* 0x10402 */
    void     (*event)(uint32_t code);                             /* 0x167A6 */
    void     (*hold_rearm)(void);                                 /* 0xA024 */
    void     (*pulse_start)(void);                                /* 0xAA60 */
    void     (*pulse_stop)(void);                                 /* 0xAAA0 */
    void     (*notify)(uint32_t v);                               /* 0x13D48 */
    void     (*changed)(void);                                    /* 0x13C4E tail */
} md_env_t;

typedef struct { uint8_t lock, mode, flag; uint8_t cfg4, alt, kind; } md_t;       /* alt = GP+354 */
enum { CB_CLEAR_FLAG = 0xAAD8 };

void mode_set(const md_env_t *e, md_t *s, uint32_t v);

/* 0xAC78: s0 = request 1..3. Needs cfg4&6 != 0, !(cfg4&32) and probe() == 4. */
void mode_dispatch(const md_env_t *e, md_t *s, uint32_t s0) {
    uint32_t c = s->cfg4 & 6u;
    if (!c || (s->cfg4 & 32u)) return;
    uint32_t r = e->probe();
    if (r != 4u) return;
    int hit;
    if (s0 == 1) hit = (c == 2u);
    else if (s0 == 2) hit = (c == r);          /* r == 4 */
    else if (s0 == 3) hit = (c == 6u);
    else return;
    if (!hit) return;
    if (e->enabled()) { e->stop(); return; }
    s->flag = 1;
    e->timer_start(CB_CLEAR_FLAG, 0, 2000, 0);
    if (s0 != 1 || s->alt) return;
    e->request(1);
    if (s0 < (uint8_t)(s->kind - 1u)) return;
    if (!e->metric()) return;
    if ((uint8_t)(s->kind - 1u) < 2u && !s->lock) mode_set(e, s, 1);             /* 0xADB8 tail */
}

/* 0xAD48: change the mode value; notify and (re)configure. */
void mode_set(const md_env_t *e, md_t *s, uint32_t v) {
    if (s->mode == (uint8_t)v) return;
    s->mode = (uint8_t)v;
    e->event((v == 0) + 80u);
    if (s->mode) {
        e->hold_rearm();
        if (s->flag) { s->flag = 0; e->timer_cancel(CB_CLEAR_FLAG); e->stop(); }
        else mode_dispatch(e, s, 3);                           /* 0xAC78(3) */
        e->pulse_start();
    } else {
        e->pulse_stop();
    }
    e->notify(0);
    e->changed();
}

/* 0xADD6: apply a bit of msg[6] when kind allows: for kind 7 and 8 bit 5 (u16 load >> 5), for every other kind the
 * loaded byte is masked with 1 directly (bit 0) - the original's second path skips the shift. */
void mode_from_frame(const md_env_t *e, md_t *s, const uint8_t *m) {
    if ((uint8_t)(s->kind - 1u) <= 1u || s->lock) return;
    uint32_t sel = (uint8_t)(s->kind - 7u);
    mode_set(e, s, sel > 1u ? (m[6] & 1u) : ((m[6] >> 5) & 1u));
}
