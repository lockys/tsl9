/* Readable C for original v4.1.60 0xF414..0xF860 (image base 0x8000): the setters/getters and timer callbacks that
 * fill the pending-request block at RAM 0x2000BF90 consumed by apply_overrides (0xF1C2, see
 * ../v4160-f0d0-frame-overrides-readable). `G` below is the global 12-byte frame at RAM 0x2000C1D0.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {            /* RAM 0x2000BF90, same layout as fo_state_t */
    uint8_t req_6_345, req_5_123, req_6_01, seen_9_5, want_9_5, seen_3_0, strip, hold3_a;
    uint8_t req_10_34, req_6_7, req_3_5, hold3_b, hold5_b, set3_a, val3_a, set5_a;
    uint8_t val5_a, blink_a_phase, set3_b, val3_b, set5_b, val5_b, blink_b_step, group_on;
} os_state_t;

typedef struct {
    void     (*apply)(uint8_t *frame, uint32_t force);                        /* 0xF1C2 apply_overrides */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    uint32_t (*timer_cancel)(uint32_t cb);                                    /* 0x90B0 */
    void     (*frame_get)(uint32_t a0, uint32_t a1, uint8_t *frame);          /* 0x82A8 */
    void     (*report)(uint32_t v);                                           /* 0x9792 */
    void     (*changed)(uint32_t v);                                          /* 0x13D48 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
    uint8_t  *G;                                                              /* RAM 0x2000C1D0 */
} os_env_t;

enum { CB_HOLD_END = 0xF468, CB_BLINK_A = 0xF4D0, CB_BLINK_B = 0xF578, CB_STRIP_END = 0xF0C6 };

static uint8_t put_bit(uint8_t byte, unsigned bit, uint32_t on) {
    return (uint8_t)((byte & ~(1u << bit)) | ((on & 1u) << bit));
}

/* 0xF414: hold frame[3] bit 3 for 5000 ticks (a repeated call only restarts the timer). */
void hold3_start(const os_env_t *e, os_state_t *s) {
    if (!s->hold3_a) { s->hold3_a = 1; e->apply(e->G, 1); }
    e->timer_start(CB_HOLD_END, 0, 5000, 0);
}

/* 0xF468 */
void hold3_end(const os_env_t *e, os_state_t *s) { s->hold3_a = 0; e->apply(e->G, 1); }

/* 0xF4D0: blink A, 50-tick half period. Drives frame[3] bit 3 and/or frame[5] bit 7 of frame (1, 2) with the phase,
 * and records the bit values that were in the frame after that. */
void blink_a_tick(const os_env_t *e, os_state_t *s) {
    uint8_t f[12];
    e->frame_get(1, 2, f);
    s->blink_a_phase = !s->blink_a_phase;
    e->timer_start(CB_BLINK_A, 0, 50, 0);
    if (s->set3_a) f[3] = put_bit(f[3], 3, s->blink_a_phase);
    s->val3_a = (f[3] >> 3) & 1u;
    if (s->set5_a) f[5] = put_bit(f[5], 7, s->blink_a_phase);
    s->val5_a = f[5] >> 7;
    e->apply(f, 1);
}

/* 0xF578: blink B, pattern on/off/on/off with 135-tick steps followed by a 1500-tick pause. */
void blink_b_tick(const os_env_t *e, os_state_t *s) {
    uint8_t f[12];
    uint32_t on;
    e->frame_get(1, 2, f);
    on = ~(uint32_t)s->blink_b_step & 1u;
    s->blink_b_step++;
    if (s->blink_b_step > 3) { s->blink_b_step = 0; e->timer_start(CB_BLINK_B, 0, 1500, 0); }
    else                     e->timer_start(CB_BLINK_B, 0, 135, 0);
    if (s->set3_b) f[3] = put_bit(f[3], 3, on);
    s->val3_b = (f[3] >> 3) & 1u;
    if (s->set5_b) f[5] = put_bit(f[5], 7, on);
    s->val5_b = f[5] >> 7;
    e->apply(f, 1);
}

/* 0xF47E: common on/off for one of the two outputs of a blinker. `other` is the enable of the second output that
 * shares the same tick; the tick is only started/cancelled when that one is idle. */
static void blink_switch(const os_env_t *e, os_state_t *s, uint8_t *phase, uint8_t *enable, uint32_t on,
                         uint32_t report, uint8_t other, uint32_t cb) {
    *enable = (uint8_t)on;
    if (on) {
        if (!other) {
            *phase = 0;
            if (cb == CB_BLINK_A) blink_a_tick(e, s); else blink_b_tick(e, s);
        }
    } else {
        e->apply(e->G, 1);
        if (!other) e->timer_cancel(cb);
    }
    if (report) e->report(on);
    e->changed(0);
}

/* 0xF688 / 0xF6BA / 0xF6EC / 0xF71E */
void blink_a3_set(const os_env_t *e, os_state_t *s, uint32_t on, uint32_t report) {
    blink_switch(e, s, &s->blink_a_phase, &s->set3_a, on, report, s->set5_a, CB_BLINK_A);
}
void blink_a5_set(const os_env_t *e, os_state_t *s, uint32_t on, uint32_t report) {
    blink_switch(e, s, &s->blink_a_phase, &s->set5_a, on, report, s->set3_a, CB_BLINK_A);
}
void blink_b3_set(const os_env_t *e, os_state_t *s, uint32_t on, uint32_t report) {
    blink_switch(e, s, &s->blink_b_step, &s->set3_b, on, report, s->set5_b, CB_BLINK_B);
}
void blink_b5_set(const os_env_t *e, os_state_t *s, uint32_t on, uint32_t report) {
    blink_switch(e, s, &s->blink_b_step, &s->set5_b, on, report, s->set3_b, CB_BLINK_B);
}

/* 0xF750 / 0xF796: steady frame[5] bit 7 / frame[3] bit 3 */
void hold5_b_set(const os_env_t *e, os_state_t *s, uint32_t v, uint32_t report) {
    s->hold5_b = (uint8_t)v;
    e->apply(e->G, 1);
    if (report) e->report(v);
}
void hold3_b_set(const os_env_t *e, os_state_t *s, uint32_t v, uint32_t report) {
    s->hold3_b = (uint8_t)v;
    e->apply(e->G, 1);
    if (report) e->report(v);
}

/* 0xF630 / 0xF63C: strip mode, permanent or for 10000 ticks (ended by 0xF0C6) */
void strip_on(os_state_t *s) { s->strip = 1; }
void strip_on_timed(const os_env_t *e, os_state_t *s) { s->strip = 1; e->timer_start(CB_STRIP_END, 0, 10000, 0); }

/* small setters */
void req_6_7_set(os_state_t *s)                  { s->req_6_7 = 1; }                          /* 0xF666 */
void req_10_34_set(const os_env_t *e, os_state_t *s, uint32_t v) { s->req_10_34 = (uint8_t)v; e->report(v); } /* 0xF672 */
void req_6_01_set(os_state_t *s, uint32_t on)    { s->req_6_01 = (uint8_t)((on != 0) + 1u); } /* 0xF7DC: 1 or 2 */
void want_9_5_set(os_state_t *s, uint32_t v)     { s->want_9_5 = (uint8_t)v; }                /* 0xF800 */
void req_5_123_set(os_state_t *s, uint32_t v)    { s->req_5_123 = (uint8_t)v; }               /* 0xF818 */
void req_3_5_set(os_state_t *s)                  { s->req_3_5 = 1; }                          /* 0xF82C */
void want_9_5_sync(os_state_t *s)                { s->want_9_5 = s->seen_9_5; }               /* 0xF838 */
void overrides_clear(const os_env_t *e, os_state_t *s) { e->fill(s, 0, 24); }                 /* 0xF84A */

/* getters */
uint8_t seen_3_0_get(const os_state_t *s)  { return s->seen_3_0; }      /* 0xF65C */
uint8_t req_10_34_get(const os_state_t *s) { return s->req_10_34; }     /* 0xF67E */
uint8_t set3_a_get(const os_state_t *s)    { return s->set3_a; }        /* 0xF6B0 */
uint8_t set5_a_get(const os_state_t *s)    { return s->set5_a; }        /* 0xF6E2 */
uint8_t set3_b_get(const os_state_t *s)    { return s->set3_b; }        /* 0xF714 */
uint8_t set5_b_get(const os_state_t *s)    { return s->set5_b; }        /* 0xF746 */
uint8_t hold5_b_get(const os_state_t *s)   { return s->hold5_b; }       /* 0xF78C */
uint8_t hold3_b_get(const os_state_t *s)   { return s->hold3_b; }       /* 0xF7D2 */
uint8_t want_9_5_get(const os_state_t *s)  { return s->want_9_5 != 0; } /* 0xF80A */
uint8_t group_on_get(const os_state_t *s)  { return s->group_on; }      /* 0xF822 */

/* 0xF7EC: bits 4..6 of the byte at RAM 0x2000C1C1 equal 2 */
uint8_t c1c1_field_is_2(uint8_t c1c1) { return (c1c1 & 0x70u) == 0x20u; }
