/* Readable C for original v4.1.60 0xAE0E..0xB05C (image base 0x8000): handler for a received 12-byte frame (mode/state
 * tracking, optional modified-copy transmit with counter nibble and checksum) plus two wrappers. Offline structural
 * description only. T block @0x2000BEE0: +0 lock, +1 mode, +3/+4 track_a(slot/once), +5/+6 track_b, +7 hi_prev, +9 sel,
 * +10 flag_a, +11 pending; GP+184 u32 `since`, GP+188 `burst`, GP+189 `burst_val`. */
#include <stdint.h>

typedef struct {
    uint32_t (*now)(void);                                         /* 0x81B0 */
    uint32_t (*level)(void);                                       /* 0x81DE */
    uint32_t (*gate)(void);                                        /* 0x8440 */
    uint8_t  (*checksum)(const uint8_t *p, uint32_t n);            /* 0xED00 */
    void     (*send)(const uint8_t *f);                            /* 0x12A08 */
    void     (*pulse)(void);                                       /* 0xAA2E */
    void     (*rf)(void);                                          /* 0x17320 */
    void     (*event)(uint32_t code);                              /* 0x167A6 */
    void     (*track)(uint8_t *once, uint8_t *slot, uint32_t val, uint32_t ev, uint32_t cb); /* 0xAB08 */
    uint32_t (*set8)(uint32_t v);                                  /* 0xAB7C */
    void     (*changed)(void);                                     /* 0x13C4E */
    void     (*mode_set)(uint32_t v);                              /* 0xAD48 */
    uint32_t (*precheck)(void);                                    /* 0x1069E */
    void     (*r820c)(uint32_t v);                                 /* 0x820C */
    void     (*copy)(void *dst, const void *src, uint32_t n);      /* *(0x4004C) */
} fh_env_t;

typedef struct {
    uint8_t lock, mode, p2, slot_a, once_a, slot_b, once_b, hi_prev, p8, sel, flag_a, pending;
    uint32_t since; uint8_t burst, burst_val;
} fh_t;

void frame_handler(const fh_env_t *e, fh_t *s, const uint8_t *msg) {
    uint8_t f[12];
    uint32_t s1 = 0;
    s->lock = 1;
    uint32_t sel = msg[3] & 15u;
    if (s->sel != sel) { s->sel = (uint8_t)sel; e->mode_set((uint32_t)(sel - 3u) < 4u); s1 = 1; }
    if ((uint16_t)(msg[0] | (msg[1] << 8)) == 921u && msg[11] == 1u) {          /* 0xAE4C */
        uint32_t s2 = s->mode;
        e->copy(f, msg, 12);
        if (!s2) {
            if (s->since) s->since = 0;
        } else {
            if (!s->since) s->since = e->now();
            s2 = 0;
            if ((f[8] & 60u) == 16u && (e->level() & 2u)) {
                uint32_t g = e->gate();
                if (g && e->now() - s->since <= 11999u) { f[8] = (uint8_t)((f[8] & ~60u) | 4u); s2 = g; }
            }
        }
        if (s->pending) { s->burst = 6; s->burst_val = (uint8_t)(s->pending + 3u); s->pending = 0; }
        int send;
        if (s->burst) {
            s->burst--;
            f[8] = (uint8_t)((f[8] & ~60u) | ((s->burst_val & 15u) << 2));
            send = 1;
        } else send = (s2 != 0);
        if (send) {                                                              /* 0xAEE0 */
            f[9] = (uint8_t)((f[9] & 15u) | (((f[9] >> 4) + 1u) << 4));
            f[10] = e->checksum(f, 7);
            e->send(f);
        }
    }
    if ((((msg[8] >> 2) + 13u) & 15u) > 4u) {                                    /* 0xAF4C */
        if (s->flag_a) { e->event(157); s->flag_a = 0; s1 = 1; }
    } else {
        e->pulse(); e->rf();
        if (!s->flag_a) { s->flag_a = 1; s1 = 1; e->event(152); }
    }
    uint32_t hi = msg[3] >> 4;                                                   /* 0xAF84 */
    if (s->hi_prev != hi) {
        s->hi_prev = (uint8_t)hi;
        e->track(&s->once_a, &s->slot_a, (hi & 3u) != 0, 153, 0xAAF2u);
        e->track(&s->once_b, &s->slot_b, ((s->hi_prev >> 2) & 3u) != 0, 155, 0xAAE2u);
        s1 = 1;
    }
    if (e->set8(msg[4] & 31u) || s1) e->changed();
}

void frame_wrap1(const fh_env_t *e, fh_t *s, const uint8_t *msg) { if (e->precheck()) { e->r820c(1); frame_handler(e, s, msg); } }  /* 0xB036 */
void frame_wrap2(const fh_env_t *e, fh_t *s, const uint8_t *msg) { if (e->precheck()) { e->r820c(2); frame_handler(e, s, msg); } }  /* 0xB05C */
