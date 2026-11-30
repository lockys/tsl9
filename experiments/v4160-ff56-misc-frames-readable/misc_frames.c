/* Readable C for original v4.1.60 0xFF56..0x10288 (image base 0x8000): a frame-variant detector with its request
 * sender, four value decoders (RAM 0x2000BFA8 block) and the "momentary action" helper used by input_dispatch.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0, uint32_t a1);                /* jal/tail to `addr`, returns a0 */
    void     (*changed)(void);                                                /* 0x13C4E */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    uint8_t  (*frame_sum_skip)(const uint8_t *frame, uint32_t skip);          /* 0xED00 */
    void     (*frame_send)(const uint8_t *frame);                             /* 0x12A08 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} mf_env_t;

/* ---- variant detector and request (GP+300..302, GP+354) ------------------------------------------------------------ */

typedef struct {
    uint8_t req_kind;       /* GP+300: 1..4 selects one of frame[4] bits 4, 5, 7, 6 */
    uint8_t req_left;       /* GP+301: remaining sends */
    uint8_t match_count;    /* GP+302 */
    uint8_t variant;        /* GP+354: set once five frames carried a sum in frame[3] and a counter in frame[4] */
} mf_variant_t;

/* 0xFF56 */
void variant_detect(const mf_env_t *e, mf_variant_t *s, const uint8_t *frame) {
    if (s->variant || frame[4] > 15) return;
    if (frame[3] != e->frame_sum_skip(frame, 0)) return;
    if (++s->match_count > 4) { s->match_count = 0; s->variant = 1; }
}

/* 0xFFA4: send a pending request in the detected variant (counter + 1, request bit, new sum). */
void variant_request_send(const mf_env_t *e, mf_variant_t *s, uint8_t *frame) {
    uint8_t v;
    if (!s->req_left || !s->variant) return;
    v = (uint8_t)((frame[4] + 1u) & 15u);
    switch (s->req_kind) {
    case 1: v |= 0x10; break;
    case 2: v |= 0x20; break;
    case 3: v |= 0x80; break;
    case 4: v |= 0x40; break;
    default: break;
    }
    frame[4] = v;
    frame[3] = e->frame_sum_skip(frame, 0);
    s->req_left--;
    e->frame_send(frame);                               /* tail call */
}

/* 0x10022 / 0x10032 */
void variant_request(mf_variant_t *s, uint32_t kind, uint32_t repeat) {
    s->req_kind = (uint8_t)kind;
    s->req_left = repeat ? 10 : 1;
}
void variant_request_clear(const mf_env_t *e, mf_variant_t *s) { e->fill(s, 0, 3); }

/* ---- decoded values (RAM 0x2000BFA8, 12 bytes) --------------------------------------------------------------------- */

typedef struct {
    uint32_t total;         /* +0  32-bit little-endian value from frame[3..6], divided by 100 */
    int16_t  signed14;      /* +4  14-bit signed value */
    int16_t  signed11[2];   /* +6  two 11-bit signed values */
    uint8_t  flag;          /* +10 frame[4] bit 0 */
    uint8_t  pad;
} mf_values_t;

/* 0x10044 */
void total_update(const mf_env_t *e, mf_values_t *v, const uint8_t *frame) {
    uint32_t raw = (uint32_t)frame[3] | ((uint32_t)frame[4] << 8) | ((uint32_t)frame[5] << 16) | ((uint32_t)frame[6] << 24);
    if (raw == 0xFFFFFFFFu) return;                     /* "not available" */
    raw /= 100u;
    if (v->total == raw) return;
    v->total = raw;
    e->changed();
}
uint32_t total_get(const mf_values_t *v) { return v->total; }                   /* 0x1008A */

/* 0x10096 */
void signed14_update(const mf_env_t *e, mf_values_t *v, const uint8_t *frame) {
    uint32_t raw = ((uint32_t)(frame[4] & 0x3Fu) << 8) | frame[3];
    int16_t val = (int16_t)((raw ^ 0x2000u) - 0x2000u);                         /* sign-extend 14 bits */
    if (v->signed14 == val) return;
    v->signed14 = val;
    e->changed();
}
int32_t signed14_get(const mf_values_t *v) { return v->signed14; }              /* 0x100C8 */

/* 0x100D6 */
void flag_update(const mf_env_t *e, mf_values_t *v, const uint8_t *frame) {
    uint8_t b = frame[4] & 1u;
    if (v->flag == b) return;
    v->flag = b;
    e->changed();
}
uint8_t flag_get(const mf_values_t *v) { return v->flag; }                      /* 0x100F6 */

/* 0x10100 */
void signed11_update(const mf_env_t *e, mf_values_t *v, const uint8_t *frame, uint32_t idx) {
    uint32_t raw = ((uint32_t)(frame[4] & 7u) << 8) | frame[3];
    int16_t val = (int16_t)((raw ^ 0x400u) - 0x400u);                           /* sign-extend 11 bits */
    if (v->signed11[idx] == val) return;
    v->signed11[idx] = val;
    e->changed();
}

/* 0x10130: reported as 0 for kinds 7 and 8 (GP+357). */
int32_t signed11_get(const mf_values_t *v, uint32_t idx, uint8_t kind_357) {
    if ((uint8_t)(kind_357 - 7u) <= 1u) return 0;
    return v->signed11[idx];
}

void values_clear(const mf_env_t *e, mf_values_t *v) { e->fill(v, 0, 12); }     /* 0x10158 */

/* ---- momentary actions (GP+304..307) ------------------------------------------------------------------------------- */

typedef struct { uint8_t on_bd6e, on_cc8c, on_f688, on_f6ba; } mf_moment_t;    /* GP+304 */

enum { CB_MOMENT_RESTORE = 0x1016E };

/* 0x1016E: while 0xB6A8() stays true poll every 100 ticks; afterwards switch off whatever moment_start enabled. */
void moment_restore(const mf_env_t *e, mf_moment_t *m) {
    if (e->call(0xB6A8, 0, 0)) { e->timer_start(CB_MOMENT_RESTORE, 0, 100, 0); return; }
    if (m->on_bd6e) { m->on_bd6e = 0; e->call(0xBD6E, 0, 0); }
    if (m->on_cc8c) { m->on_cc8c = 0; e->call(0xCC8C, 0, 0); }
    if (m->on_f688) { m->on_f688 = 0; e->call(0xF688, 0, 0); }
    if (m->on_f6ba) { m->on_f6ba = 0; e->call(0xF6BA, 0, 0); }                  /* tail call */
}

/* 0x101DE: switch one of four functions on (each gated by a cfg bit) and arrange for the automatic switch-off. */
void moment_start(const mf_env_t *e, mf_moment_t *m, uint32_t which, const uint8_t *cfg) {
    switch (which) {
    case 0: if (!(cfg[3] & 0xC0)) return; m->on_bd6e = 1; e->call(0xBD6E, 1, 0); break;
    case 1: if (!(cfg[1] & 0x03)) return; m->on_cc8c = 1; e->call(0xCC8C, 1, 0); break;
    case 2: if (!(cfg[6] & 0x20)) return; m->on_f688 = 1; e->call(0xF688, 1, 1); break;
    case 3: if (!(cfg[7] & 0x40)) return; m->on_f6ba = 1; e->call(0xF6BA, 1, 1); break;
    default: return;
    }
    moment_restore(e, m);                               /* tail call */
}

void moment_clear(const mf_env_t *e, mf_moment_t *m) { e->fill(m, 0, 4); }      /* 0x10276 */
