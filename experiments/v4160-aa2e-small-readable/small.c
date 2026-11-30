/* Readable C for original v4.1.60 0xAA2E..0xAC78 (image base 0x8000): small event/flag helpers. Offline structural
 * description only. T block @0x2000BEE0: +0 lock, +2 f2, +4 f4, +6 f6, +7 g7, +8 g8, +9 g9. GP+354 `alt`. u16 @0x2000C268 `bits`. */
#include <stdint.h>

typedef struct {
    uint32_t (*enabled)(void);                                    /* 0x8202 */
    uint32_t (*gate)(void);                                       /* 0x8440 */
    void     (*act)(uint32_t a, uint32_t b);                      /* 0x17344 tail */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*timer_cancel)(uint32_t cb);                        /* 0x90B0 */
    void     (*event)(uint32_t code);                             /* 0x167A6 */
    void     (*out)(uint32_t code);                               /* 0xB6F4 */
    void     (*changed)(void);                                    /* 0x13C4E tail */
    void     (*alt_out)(uint32_t a, uint32_t b, uint32_t c);      /* 0xD05C tail */
} sm_env_t;

typedef struct { uint8_t lock, p1, f2, p3, f4, p5, f6, g7, g8, g9; } sm_t;
enum { CB_PULSE = 0xAA2E, CB_OUT13 = 0xAB02 };

void sm_pulse(const sm_env_t *e, uint32_t cfg4) {                         /* 0xAA2E */
    if (!(cfg4 & 16u)) return;
    if (e->enabled() && !e->gate()) e->act(1, 0);
}
void sm_pulse_start(const sm_env_t *e, uint32_t cfg4) {                   /* 0xAA60 */
    if (!(cfg4 & 16u)) return;
    if (e->gate()) return;
    e->timer_start(CB_PULSE, 1, 1000, 0);
    e->act(1, 0);
}
void sm_pulse_stop(const sm_env_t *e, uint32_t cfg4) {                    /* 0xAAA0 */
    if (!(cfg4 & 16u)) return;
    if (!e->gate()) return;
    e->timer_cancel(CB_PULSE);
    e->act(0, 0);
}
void sm_clear_f2(sm_t *s) { s->f2 = 0; }                                  /* 0xAAD8 */
void sm_clear_f6(const sm_env_t *e, sm_t *s) { s->f6 = 0; e->event(156); }/* 0xAAE2 */
void sm_clear_f4(const sm_env_t *e, sm_t *s) { s->f4 = 0; e->event(154); }/* 0xAAF2 */
void sm_out13(const sm_env_t *e) { e->out(13); }                          /* 0xAB02 */

/* 0xAB08: latch-and-notify. `once` = byte that remembers the event was sent, `slot` = tracked value, `val` new value. */
void sm_track(const sm_env_t *e, uint8_t *once, uint8_t *slot, uint32_t val, uint32_t ev, uint32_t cb) {
    if (*slot == val) return;
    if (val) {
        if (!*once) { *once = 1; e->event(ev); }
        e->timer_cancel(cb);
    } else {
        e->timer_start(cb, 0, 1000, 0);
    }
    *slot = (uint8_t)val;
}
uint32_t sm_get9(const sm_t *s) { return s->g9; }                         /* 0xAB5E */
uint32_t sm_get8(const sm_t *s) { return s->g8; }                         /* 0xAB68 */
uint32_t sm_get7(const sm_t *s) { return s->g7; }                         /* 0xAB72 */

uint32_t sm_set8(const sm_env_t *e, sm_t *s, uint32_t v) {                /* 0xAB7C */
    uint32_t old = s->g8;
    if (old == v) return 0;
    if (e->enabled()) {
        if (v < old) e->event(150);
        else if (v > old) e->event(151);
    }
    s->g8 = (uint8_t)v;
    return 1;
}
void sm_from_frame(const sm_env_t *e, sm_t *s, const uint8_t *m) {        /* 0xABC4 */
    if (s->lock) return;
    uint32_t v = (uint8_t)((m[4] & 31u) - 1u);
    if (sm_set8(e, s, v)) e->changed();
}
uint32_t sm_lock_get(const sm_t *s) { return s->lock; }                    /* 0xABF2 */
uint32_t sm_bit8(uint16_t bits) { return (bits >> 8) & 1u; }              /* 0xABFC */

/* 0xAC0A: x = request; alt = GP+354. */
void sm_request(const sm_env_t *e, uint32_t alt, uint32_t x, uint16_t bits) {
    if (!alt) {
        if (!x) { e->alt_out(1, 1, 0); return; }
        e->alt_out(3, ((bits >> 8) & 1u) ? 2u : 1u, 0);
        return;
    }
    if (e->enabled() == x) return;
    e->out(13);
    if (!x) return;
    if (!((bits >> 8) & 1u)) return;
    e->timer_start(CB_OUT13, 0, 300, 0);
}
