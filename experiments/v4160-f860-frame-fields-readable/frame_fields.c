/* Readable C for original v4.1.60 0xF860..0xFB1E (image base 0x8000): three more "observe a frame bit / apply the
 * wanted value / resend" handlers with their setters. State lives at GP+276..GP+286.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0);       /* jal/tail to `addr`, returns a0 */
    void     (*report)(uint32_t v);                     /* 0x9792 */
    void     (*changed)(uint32_t v);                    /* 0x13D48 */
    uint8_t  (*frame_sum_skip)(const uint8_t *frame, uint32_t skip);          /* 0xED00 */
    void     (*frame_send)(const uint8_t *frame);       /* 0x12A08 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} ff_env_t;

typedef struct {            /* GP+276 */
    uint8_t seen_3_5;       /* +276 last observed frame[3] bit 5 */
    uint8_t want_3_5;       /* +277 wanted frame[3] bit 5 */
    uint8_t req_6_1;        /* +278 request frame[6] bit 1 */
    uint8_t req_6_0;        /* +279 request frame[6] bit 0 (exclusive with req_6_1) */
    uint8_t sel_6_67;       /* +280 0 = take the selection from cfg[1] bits 5..6, else 1..3 */
} ff_a_t;

typedef struct {            /* GP+284 */
    uint8_t req_4_123;      /* +284 1: frame[4] bits 1..3 = 1, 2: = 3 */
    uint8_t seen_4_0;       /* +285 last observed frame[4] bit 0 */
    uint8_t want_4_0;       /* +286 wanted frame[4] bit 0 */
} ff_b_t;

/* ROM 0x1AB50: frame[5] bits 0..4 by cfg[0] >> 5.  ROM 0x1AB58: threshold by cfg[0] & 7. */
extern const uint8_t FF_LEVEL_5[8];
extern const uint8_t FF_THRESHOLD[8];
const uint8_t FF_LEVEL_5[8]   = { 0, 0, 5, 10, 20, 31, 0, 0 };
const uint8_t FF_THRESHOLD[8] = { 255, 51, 76, 102, 127, 153, 178, 204 };

static uint8_t put_bit(uint8_t byte, unsigned bit, uint32_t on) {
    return (uint8_t)((byte & ~(1u << bit)) | ((on & 1u) << bit));
}

/* 0xF860: observe frame[3] bit 5, apply the pending fields; when something changed bump the counter nibble in
 * frame[9], recompute the checksum (last payload byte) and send. */
void frame_a_update(const ff_env_t *e, ff_a_t *s, uint8_t *frame, const uint8_t *cfg) {
    static const uint8_t SEL_6_67[4] = { 0x00, 0x80, 0x40, 0x00 };
    uint8_t b = (frame[3] >> 5) & 1u;
    uint32_t sel;
    int changed = 0, field = 0;

    if (s->seen_3_5 != b) {
        s->seen_3_5 = b;
        s->want_3_5 = b;
        e->changed(0);
        e->call(0x13C4E, 0);
    }
    if (s->seen_3_5 != s->want_3_5) { frame[3] = put_bit(frame[3], 5, s->want_3_5); changed = 1; }
    if (cfg[0] & 0xE0) { frame[5] = (uint8_t)((frame[5] & ~0x1Fu) | FF_LEVEL_5[cfg[0] >> 5]); changed = 1; }
    if (s->req_6_1)      { frame[6] |= 2; changed = 1; }
    else if (s->req_6_0) { frame[6] |= 1; changed = 1; }

    sel = s->sel_6_67;
    if (!sel && (cfg[1] & 0x60)) sel = (cfg[1] >> 5) & 3u;
    if ((s->sel_6_67 || (cfg[1] & 0x60)) && SEL_6_67[sel] != (frame[6] & 0xC0u)) {
        frame[6] = (uint8_t)((frame[6] & 0x3Fu) | SEL_6_67[sel]);
        field = 1;
    }
    if (!changed && !field) return;

    frame[9] = (uint8_t)(frame[9] + 16u);
    frame[2 + frame[2]] = e->frame_sum_skip(frame, 7);
    e->frame_send(frame);                               /* tail call */
}

/* 0xF97C / 0xF992 */
void want_3_5_set(const ff_env_t *e, ff_a_t *s, uint32_t v) { s->want_3_5 = (uint8_t)v; e->report(v); e->changed(0); }
uint8_t want_3_5_get(const ff_a_t *s) { return s->want_3_5; }

/* 0xF998 */
void sel_6_67_set(ff_a_t *s, uint32_t v) { if (v <= 3) s->sel_6_67 = (uint8_t)v; }

/* 0xF9A4: only while 0xD052() == 1; the two requests exclude each other. */
static void req_6_set(const ff_env_t *e, ff_a_t *s, uint32_t v, uint32_t bit1) {
    if (e->call(0xD052, 0) == 1u) {
        if (bit1) { s->req_6_1 = (uint8_t)v; if (v) s->req_6_0 = 0; }
        else      { s->req_6_0 = (uint8_t)v; if (v) s->req_6_1 = 0; }
        e->report(v);
    } else {
        e->call(0x9508, 0);
    }
    e->changed(0);
}
void req_6_1_set(const ff_env_t *e, ff_a_t *s, uint32_t v) { req_6_set(e, s, v, 1); }   /* 0xFA24 */
void req_6_0_set(const ff_env_t *e, ff_a_t *s, uint32_t v) { req_6_set(e, s, v, 0); }   /* 0xFA30 */
uint8_t req_6_1_get(const ff_a_t *s) { return s->req_6_1; }                             /* 0xFA2A */
uint8_t req_6_0_get(const ff_a_t *s) { return s->req_6_0; }                             /* 0xFA36 */

/* 0xF9EC: automatic want_3_5 from a measured level, when cfg[0] bits 0..2 select a threshold. */
void want_3_5_auto(const ff_env_t *e, ff_a_t *s, uint32_t level, uint8_t cfg0) {
    uint8_t on;
    if (!(cfg0 & 7)) return;
    on = level >= FF_THRESHOLD[cfg0 & 7];
    if (s->want_3_5 == on) return;
    s->want_3_5 = on;
    e->changed(0);
}

void want_3_5_sync(ff_a_t *s) { s->want_3_5 = s->seen_3_5; }                    /* 0xFA3C */
void req_6_clear(ff_a_t *s)   { s->req_6_1 = 0; s->req_6_0 = 0; }               /* 0xFA4A */
void ff_a_clear(const ff_env_t *e, ff_a_t *s) { e->fill(s, 0, 5); }             /* 0xFA50 */

/* 0xFA62: track frame[4] bits 1..3 in GP+281; a change calls 0xFD6A(0). */
void observe_4_123(const ff_env_t *e, uint8_t *seen, const uint8_t *frame) {
    uint8_t v = (frame[4] >> 1) & 7u;
    if (*seen == v) return;
    *seen = v;
    e->call(0xFD6A, 0);
}

/* 0xFA7C */
void frame_b_update(const ff_env_t *e, ff_b_t *s, uint8_t *frame) {
    int changed = 0;
    uint8_t b;
    if (s->req_4_123 == 1)      { frame[4] = (uint8_t)((frame[4] & ~0x0Eu) | 2u); changed = 1; }
    else if (s->req_4_123 == 2) { frame[4] = (uint8_t)((frame[4] & ~0x0Eu) | 6u); changed = 1; }
    b = frame[4] & 1u;
    if (s->seen_4_0 != b) { s->seen_4_0 = b; s->want_4_0 = b; }
    if (s->want_4_0 != s->seen_4_0) { frame[4] = put_bit(frame[4], 0, s->want_4_0); changed = 1; }
    if (changed) e->frame_send(frame);                  /* tail call */
}

void want_4_0_set(const ff_env_t *e, ff_b_t *s, uint32_t v) { s->want_4_0 = (uint8_t)v; e->report(v ^ 1u); } /* 0xFAE6 */
uint8_t want_4_0_get(const ff_b_t *s) { return s->want_4_0; }                   /* 0xFAF2 */
void req_4_123_set(ff_b_t *s, uint32_t v) { s->req_4_123 = (uint8_t)v; }        /* 0xFAF8 */
void want_4_0_sync(ff_b_t *s) { s->want_4_0 = s->seen_4_0; }                    /* 0xFAFE */
void ff_b_clear(const ff_env_t *e, ff_b_t *s) { e->fill(s, 0, 3); }             /* 0xFB0C */
