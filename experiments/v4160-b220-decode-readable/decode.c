/* Readable C for original v4.1.60 0xB220..0xB400 (image base 0x8000): a periodic-timeout pair and small frame-field
 * decoders that store values and signal a change. Offline structural description only.
 * U block @0x2000BEEC: +4 deadline (u32 @0x2000BEF0), +8 b4 (@BEF4), +10 w6 (u16 @BEF6), +12 w8 (u16 @BEF8), +14 wa (u16 @BEFA).
 * GP+196 `a`, +198 `step`, +199 `seq`, +352 `seq_at_4`, cfg[96]>>6 selects the timeout table. */
#include <stdint.h>

typedef struct {
    void     (*fill)(void *dst, uint32_t v, uint32_t n);          /* *(0x40048) */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*timer_cancel)(uint32_t cb);                        /* 0x90B0 */
    void     (*profile_set)(uint32_t idx);                        /* 0x9454 tail */
    uint32_t (*gate_a)(void);                                     /* 0xF65C */
    uint32_t (*gate_b)(void);                                     /* 0xD3E8 */
    uint32_t (*now)(void);                                        /* 0x81B0 */
    void     (*changed)(void);                                    /* 0x13C4E tail */
} dc_env_t;

typedef struct { uint8_t step, seq, seq_at_4; uint8_t cfg96; uint32_t deadline; uint8_t b4; uint16_t w6, w8, wa; } dc_t;

enum { CB_TIMEOUT = 0xB254, CB_ARM = 0xB29A };
static const uint8_t TIMEOUT_MIN[4] = { 0, 1, 5, 10 };             /* x 60000 ticks */

/* 0xB220 */
void step_advance(const dc_env_t *e, dc_t *d) {
    d->step = (uint8_t)(0x80u | ((((uint32_t)d->step & 127u) + 1u) % 3u));
    e->profile_set(1);
}
/* 0xB242 */
void clear_a(const dc_env_t *e, uint8_t *gp196) { e->fill(gp196, 0, 3); }
/* 0xB254: timeout callback. */
void timeout_cb(const dc_env_t *e, dc_t *d) {
    if (!(d->cfg96 & 192u) || !d->deadline) return;
    d->deadline = 0;
    e->timer_cancel(CB_TIMEOUT);
    e->timer_cancel(CB_ARM);
}
/* 0xB29A: arm the timeout from the selected table entry. */
void timeout_arm(const dc_env_t *e, dc_t *d) {
    if (e->gate_a() || e->gate_b()) return;
    uint32_t interval = (uint32_t)TIMEOUT_MIN[d->cfg96 >> 6] * 60000u;
    d->deadline = e->now() + interval;
    e->timer_start(CB_TIMEOUT, 0, interval, 0);
}
/* 0xB2FE: sequence tracker (msg[3]&7) + 11-bit field decode. */
void seq_field(const dc_env_t *e, dc_t *d, const uint8_t *m) {
    uint32_t k = m[3] & 7u, q = d->seq;
    d->seq_at_4 = (q == 4u);
    int decode = 0;
    if (k == 0) { if (q == 4u) { d->seq = 0; return; } decode = 1; }
    else if (k == 5) { if (q == 4u) return; d->seq = (uint8_t)(q + 1u); return; }
    else if (k == 4 && q == 4u) decode = 1;
    if (!decode) return;
    uint32_t v = (uint32_t)(m[6] >> 6) | ((uint32_t)m[7] << 2) | ((uint32_t)(m[8] & 1u) << 10);
    if (d->w6 == v) return;
    d->w6 = (uint16_t)v;
    e->changed();
}
/* 0xB372 */
void byte_field(const dc_env_t *e, dc_t *d, const uint8_t *m) {
    if (d->b4 == m[8]) return;
    d->b4 = m[8];
    e->changed();
}
/* 0xB390 */
void pair_field(const dc_env_t *e, dc_t *d, const uint8_t *m) {
    uint32_t a = ((uint32_t)(m[4] & 7u) << 8) | m[3], b = ((uint32_t)(m[8] & 3u) << 8) | m[7];
    if (d->w8 == a && d->wa == b) return;
    d->w8 = (uint16_t)a; d->wa = (uint16_t)b;
    e->changed();
}
uint32_t get_w6(const dc_t *d) { return d->w6; }       /* 0xB3DA */
uint32_t get_b4(const dc_t *d) { return d->b4; }       /* 0xB3E4 */
uint32_t get_wa(const dc_t *d) { return d->wa; }       /* 0xB3EE */
uint32_t get_w8(const dc_t *d) { return d->w8; }       /* 0xB3F8 */
