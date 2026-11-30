/* Readable C for original v4.1.60 0xD578..0xD69C (image base 0x8000): a two-flag tracker driven by frame bits.
 * Offline structural description only. GP bytes: 237 `latch`, 240 `cur`, 241 `rep`; cfg[9]&192 selects mode (64 / 128). */
#include <stdint.h>

typedef struct {
    void     (*fda6)(uint32_t v);                                   /* 0xFDA6 (tail on exit path) */
    uint32_t (*fda0)(void);                                         /* 0xFDA0 */
    uint32_t (*metric)(void);                                       /* 0x10402 */
    void     (*report)(void);                                       /* 0xD53C */
    void     (*event)(uint32_t code);                               /* 0x167A6 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 tail */
    void     (*timer_cancel)(uint32_t cb);                          /* 0x90B0 tail */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
} se_env_t;

/* 0xD578: v = new flag, s0 = secondary flag. */
void sensor_update(const se_env_t *e, uint8_t *cur, uint8_t *latch, uint32_t cfg9, uint32_t v, uint32_t s0) {
    if (*cur != (uint8_t)v) {
        *cur = (uint8_t)v;
        if ((cfg9 & 192u) == 64u) e->fda6(v);
        e->report();
    }
    if (*latch) {
        if (!*cur) {
            *latch = 0;
            if ((cfg9 & 192u) == 128u) e->fda6(0);
        }
    } else if (*cur && s0) {
        *latch = 1;
        if ((cfg9 & 192u) == 128u) e->fda6(1);
        if (!e->metric()) e->event(160);
    }
    if (e->fda0() != 1u) return;
    if (e->metric() > 8u) return;
    e->fda6(0);
}

/* 0xD632 / 0xD64A: derive (v, s0) from a frame and call sensor_update. */
void sensor_from_a(const se_env_t *e, uint8_t *cur, uint8_t *latch, uint32_t cfg9, const uint8_t *m) {
    sensor_update(e, cur, latch, cfg9, (((uint32_t)(m[6] | (m[7] << 8))) >> 6) & 1u, !(m[8] < 38u));
}
void sensor_from_b(const se_env_t *e, uint8_t *cur, uint8_t *latch, uint32_t cfg9, const uint8_t *m) {
    sensor_update(e, cur, latch, cfg9, (((uint32_t)(m[4] | (m[5] << 8))) >> 9) & 1u, !(m[6] < 81u));
}
uint32_t get_rep(const uint8_t *rep) { return *rep; }                   /* 0xD662 */
void rep_timer(const se_env_t *e, uint32_t on) {                        /* 0xD668 */
    if (on) e->timer_start(0xD50Au, 0, 500, 0);
    else e->timer_cancel(0xD50Au);
}
void sensor_clear(const se_env_t *e, void *gp240) { e->fill(gp240, 0, 2); }   /* 0xD68A */
