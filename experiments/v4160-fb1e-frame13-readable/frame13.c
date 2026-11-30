/* Readable C for original v4.1.60 0xFB1E..0xFF56 (image base 0x8000): requests applied to frame (1, 13) and the
 * small state machine (GP+288..GP+299) that alternates two timer callbacks around them.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0);       /* jal/tail to `addr`, returns a0 */
    uint32_t (*now)(void);                              /* 0x81B0 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    uint32_t (*timer_cancel)(uint32_t cb);              /* 0x90B0 */
    void     (*frame_get)(uint32_t a0, uint32_t a1, uint8_t *frame);          /* 0x82A8 */
    uint8_t  (*frame_sum_skip)(const uint8_t *frame, uint32_t skip);          /* 0xED00 */
    void     (*frame_send)(const uint8_t *frame);       /* 0x12A08 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} f13_env_t;

typedef struct {
    uint8_t  req_3_23;      /* GP+288: 0 none, 1 hold frame[3] bits 2..3 = 1, 2 start a 20-tick pulse, 3 pulse end */
    uint8_t  req_5_6;       /* GP+289: 0 none, 1 set frame[5] bit 6, 2 clear it once */
    uint8_t  req_3_01;      /* GP+290: 0 none, 1 want frame[3] bits 0..1 = 1, 2 want them 0 */
    uint8_t  manual;        /* GP+291 */
    uint8_t  auto_kind;     /* GP+292: 0 idle, else the kind latched by f13_auto */
    uint32_t auto_since;    /* GP+296 */
} f13_state_t;

typedef struct {            /* read-only inputs */
    const uint8_t *cfg;     /* *(GP+84) */
    uint8_t kind_357;       /* GP+357 */
    uint8_t c1d8;           /* RAM 0x2000C1D8 */
    uint8_t c257;           /* RAM 0x2000C257 */
} f13_in_t;

enum { CB_A = 0xFB1E, CB_B = 0xFB5E, CB_PULSE_END = 0xFD3E };

/* 0xFB1E: while 0xA9DE() is neither 1 nor 7 keep req_3_23 = 1 and poll every 1500 ticks. */
void f13_cb_a(const f13_env_t *e, f13_state_t *s) {
    uint32_t r = e->call(0xA9DE, 0);
    if (r == 1 || r == 7) { e->timer_cancel(CB_B); return; }
    s->req_3_23 = 1;
    e->timer_start(CB_A, 0, 1500, 0);
}

/* 0xFB5E: while 0xA9DE() == 7 request a pulse every 1500 ticks. */
void f13_cb_b(const f13_env_t *e, f13_state_t *s) {
    if (e->call(0xA9DE, 0) == 7) {
        s->req_3_23 = 2;
        s->manual = 0;
        e->timer_start(CB_B, 0, 1500, 0);
    } else {
        s->req_3_23 = 0;
        e->timer_cancel(CB_A);
    }
}

/* 0xFBA2: apply the pending requests to frame (1, 13); send (with counter nibble and checksum) when changed. */
void f13_apply(const f13_env_t *e, f13_state_t *s, const f13_in_t *in, uint8_t *frame) {
    int changed = 0;

    if (s->req_3_01 == 1) {
        if ((frame[3] & 3u) != 1u) { frame[3] = (uint8_t)((frame[3] & ~3u) | 1u); changed = 1; }
    } else if (s->req_3_01 == 2) {
        if ((frame[3] & 3u) && !e->call(0x8202, 0)) { frame[3] &= (uint8_t)~3u; changed = 1; }
    }
    if ((in->cfg[7] & 0x30) == 0x20 && (uint8_t)(in->kind_357 - 1u) > 1u) {
        if (in->c1d8 & 2) frame[4] = (uint8_t)((frame[4] & ~0x18u) | 0x10u);
        frame[6] &= (uint8_t)~1u;
        changed = 1;
    }
    if (in->cfg[1] & 0x80) { frame[3] &= 0x0F; changed = 1; }

    switch (s->req_3_23) {
    case 1:
        frame[3] = (uint8_t)((frame[3] & ~0x0Cu) | 4u);
        changed = 1;
        break;
    case 2:
        frame[3] = (uint8_t)((frame[3] & ~0x0Cu) | 4u);
        s->req_3_23 = 3;
        e->timer_start(CB_PULSE_END, 0, 20, 0);
        changed = 1;
        break;
    case 3:
        s->req_3_23 = 0;
        frame[3] &= (uint8_t)~0x0Cu;
        frame[9] = (uint8_t)(frame[9] + 16u);
        changed = 1;
        break;
    default:
        break;
    }

    if (s->req_5_6 == 1) {
        frame[5] |= 0x40;
        changed = 1;
    } else if (s->req_5_6 == 2) {
        s->req_5_6 = 0;
        frame[5] &= (uint8_t)~0x40u;
        frame[9] = (uint8_t)(frame[9] + 16u);
        changed = 1;
    }
    if (!changed) return;

    frame[9] = (uint8_t)(frame[9] + 16u);
    frame[2 + frame[2]] = e->frame_sum_skip(frame, 7);
    e->frame_send(frame);                               /* tail call */
}

/* fetch frame (1, 13) and apply when it is populated */
static void f13_refresh(const f13_env_t *e, f13_state_t *s, const f13_in_t *in) {
    uint8_t f[12];
    e->frame_get(1, 13, f);
    if (f[2]) f13_apply(e, s, in, f);
}

/* 0xFD3E */
void f13_pulse_end(const f13_env_t *e, f13_state_t *s, const f13_in_t *in) { f13_refresh(e, s, in); }

void    req_3_23_set(f13_state_t *s, uint32_t v) { s->req_3_23 = (uint8_t)v; }  /* 0xFD5E */
uint8_t req_3_23_get(const f13_state_t *s)       { return s->req_3_23; }        /* 0xFD64 */
uint8_t req_5_6_get(const f13_state_t *s)        { return s->req_5_6; }         /* 0xFDA0 */

/* 0xFD6A: v == 3 toggles between 1 and 2 (starting from the opposite of what RAM 0x2000C257 bits 0..1 show). */
void req_3_01_set(f13_state_t *s, const f13_in_t *in, uint32_t v) {
    if (v != 3) { s->req_3_01 = (uint8_t)v; return; }
    if (s->req_3_01) s->req_3_01 = s->req_3_01 == 1 ? 2 : 1;
    else             s->req_3_01 = (in->c257 & 3u) == 1u ? 2 : 1;
}

/* 0xFDA6 */
void req_5_6_set(const f13_env_t *e, f13_state_t *s, const f13_in_t *in, uint32_t on) {
    if (on) {
        if (e->call(0xD052, 0) != 4u) return;
        if (e->call(0x10402, 0) <= 8u) return;
        s->req_5_6 = 1;
    } else {
        if (s->req_5_6 != 1) { s->req_5_6 = 0; return; }
        s->req_5_6 = 2;
    }
    f13_refresh(e, s, in);
}

/* 0xFDF6 */
void req_3_23_mode(f13_state_t *s, uint32_t hold) {
    s->req_3_23 = hold ? 1 : 2;                         /* 1 = hold, 2 = pulse */
    if (!hold) s->manual = 0;
}

/* 0xFE08 */
void req_3_23_from_a9de(const f13_env_t *e, f13_state_t *s) { req_3_23_mode(s, e->call(0xA9DE, 0) == 0); }

/* 0xFE1C: switch between the two polling callbacks, first run after 500 ticks. */
void f13_poll_select(const f13_env_t *e, f13_state_t *s, uint32_t a) {
    if (a) {
        s->manual = 1;
        e->timer_cancel(CB_B);
        e->timer_start(CB_A, 0, 500, 0);
    } else {
        e->timer_cancel(CB_A);
        e->timer_start(CB_B, 0, 500, 0);
    }
}

/* 0xFE6A: automatic mode, enabled by cfg[9] bits 2..3 while 0x828C() is true. */
void f13_auto(const f13_env_t *e, f13_state_t *s, const f13_in_t *in, uint32_t active) {
    if (!(in->cfg[9] & 0x0C)) return;
    if (!e->call(0x828C, 0)) return;
    if (!active) {
        if (!s->auto_kind) return;
        if (s->auto_kind == 2) { e->timer_cancel(CB_A); e->timer_cancel(CB_B); s->req_3_23 = 1; }
        s->auto_kind = 0;
        return;
    }
    {
        uint32_t r = e->call(0xA9DE, 0);
        if (r == 1 || r == 7) {
            if (s->auto_kind) return;
            s->auto_since = e->now();
            s->auto_kind = s->manual ? 1 : (uint8_t)((in->cfg[9] >> 2) & 3u);
            e->timer_cancel(CB_A);
            e->timer_cancel(CB_B);
            s->req_3_23 = 2;
            s->manual = 0;
        } else {
            if (!s->auto_kind || s->req_3_23) return;
            if (e->call(0x81EE, 0)) return;
            if (e->now() - s->auto_since <= 1499u) return;
            s->auto_kind = 0;
        }
    }
}

/* 0xFF44 */
void f13_clear(const f13_env_t *e, f13_state_t *s) { e->fill(s, 0, 4); }
