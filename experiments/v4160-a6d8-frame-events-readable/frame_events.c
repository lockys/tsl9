/* Readable C for original v4.1.60 0xA6D8..0xAA2E (image base 0x8000): decode of a received 12-byte frame into small
 * state fields (S block @0x2000BED0) and event codes sent to 0x167A6; plus getters. Offline structural description only.
 *
 * S fields: +0 latch, +1 state, +4 stage_a, +5 stage_b, +6 f_a (msg[3]&3), +7 f_b ((msg[3]>>2)&3), +8 flag ((msg[7]>>2)&1),
 * +9 f_c ((msg[7]>>4)&3), +10 f_e ((msg[7]>>6)&1), +11 f_d (msg[7]&1), +12 hi (msg[3]>>4). GP+181 = link state, GP+357 = kind. */
#include <stdint.h>

typedef struct {
    void     (*changed)(void);                       /* 0x13C4E */
    uint32_t (*probe_cd44)(void);                    /* 0xCD44 */
    void     (*event)(uint32_t code);                /* 0x167A6 */
    uint32_t (*probe_fd64)(void);                    /* 0xFD64 */
    void     (*fd5e)(uint32_t v);                    /* 0xFD5E */
    void     (*fe6a)(uint32_t v);                    /* 0xFE6A */
    void     (*poll_ctl)(uint32_t x);                /* 0xA4EE */
    uint32_t (*enabled)(void);                       /* 0x8202 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*tail)(uint32_t a, uint32_t b);        /* 0x179FC (tail call with f_a, f_b) */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);  /* *(0x40048) */
} fe_env_t;

typedef struct { uint8_t latch, state, p2, p3, stage_a, stage_b, f_a, f_b, flag, f_c, f_e, f_d, hi; } fe_t;

void frame_events(const fe_env_t *e, fe_t *s, uint8_t *link181, uint32_t kind, const uint8_t *m) {
    uint32_t b7 = m[7];
    uint32_t fa = m[3] & 3u, fb = (m[3] >> 2) & 3u, fc = (b7 >> 4) & 3u, fd = b7 & 1u, fe = (b7 >> 6) & 1u;
    if (s->f_a != fa || s->f_b != fb || s->f_c != fc || s->f_d != fd || s->f_e != fe) {
        s->f_c = (uint8_t)fc; s->f_a = (uint8_t)fa; s->f_b = (uint8_t)fb; s->f_d = (uint8_t)fd; s->f_e = (uint8_t)fe;
        e->changed();
    }
    uint32_t flag = (m[7] >> 2) & 1u;
    if (s->flag != flag) {
        s->flag = (uint8_t)flag;
        if (!e->probe_cd44()) e->event((s->flag == 0) + 84u);
        e->changed();
    }
    uint32_t hi = m[3] >> 4;
    if (s->hi != hi) s->hi = (uint8_t)hi;

    switch (*link181) {
    case 0:
        if (e->probe_fd64() == 1) *link181 = s->hi ? 2 : 1;
        break;
    case 1: if (s->hi) *link181 = 2; break;
    case 2: if (!s->hi) { *link181 = 0; e->fd5e(0); } break;
    default: break;
    }

    uint32_t ia = (fa - 1u) & 255u, ib = (fb - 1u) & 255u;       /* 0..1 means field value 1..2 */
    switch (s->stage_a) {
    case 1:
        if (ia > 1u && ib > 1u) {
            s->stage_a = 2;
            e->timer_start(0xA4CCu, 0, (kind == 5 || kind == 10) ? 450u : 250u, 0);
        }
        break;
    case 0:
        if (ia <= 1u) {
            if (ib <= 1u) {                                     /* both in range */
                if (s->hi == 1u || s->hi == 7u) {
                    if (s->stage_b != 3) { s->stage_b = 3; e->event(94); }
                }
            } else if (s->stage_b != 1) {
                s->stage_b = 1; e->poll_ctl(1); e->event(106); e->event(108);
            }
        } else if (ib <= 1u) {
            if (s->stage_b != 2) { s->stage_b = 2; e->poll_ctl(2); e->event(107); e->event(108); }
        } else if (s->stage_b != 0) {
            if (s->stage_b <= 2u) {
                e->fe6a(0); e->poll_ctl(0); e->event((e->enabled() != 0) + 96u); e->event(109);
                s->stage_b = 0; s->latch = 0;
            } else if (s->stage_b == 3) { e->event(95); s->stage_b = 0; s->latch = 0; }
            else { s->stage_b = 0; s->latch = 0; }
        }
        break;
    case 2:
        if (ia <= 1u || ib <= 1u) s->stage_a = 0;
        break;
    default: break;
    }
    e->tail(fa, fb);
}

/* getters */
uint32_t fe_state_nonzero(const fe_t *s) { return s->state != 0; }                         /* 0xA968 */
uint32_t fe_pack(const fe_t *s) {                                                          /* 0xA976 */
    uint32_t a = ((uint32_t)(s->f_c - 1u) < 2u) | ((uint32_t)s->flag << 1);
    uint32_t b = s->flag ? 4u : ((uint32_t)s->f_d << 2);
    return (a | ((uint32_t)s->f_e << 3) | b) & 255u;
}
uint32_t fe_pair(const fe_t *s) { return (s->f_a == 2u) | (s->f_b == 2u ? 2u : 0u); }      /* 0xA9BC */
uint32_t fe_hi(const fe_t *s) { return s->hi; }                                            /* 0xA9DE */
uint32_t fe_mode(uint16_t w) {                                                             /* 0xA9E8 */
    uint32_t a = (w >> 4) & 3u, b = (w >> 12) & 3u;
    if (a == 1u) return 1; if (b == 1u) return 1; if (a == 2u) return 2; if (b == 2u) return 2; return 0;
}
void fe_clear(const fe_env_t *e, fe_t *s) { e->fill(s, 0, 13); }                          /* 0xAA18 */
