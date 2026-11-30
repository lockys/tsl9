/* Readable C for original v4.1.60 0xB082..0xB220 (image base 0x8000): small selectors and frame touch-ups.
 * Offline structural description only. GP bytes: 192..195 `ramp[4]`, 196 `mode_req`, 197 `send_once`, 198 `step`. */
#include <stdint.h>

typedef struct {
    uint32_t (*state_nonzero)(void);                              /* 0xA968 */
    uint32_t (*enabled)(void);                                    /* 0x8202 */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);          /* *(0x40048) */
    uint32_t (*register_cb)(uint32_t code_addr);                  /* *(0x40080) */
    void     (*arm)(uint32_t ch, uint32_t mask, uint32_t ticks);  /* *(0x4022C) tail */
    void     (*send)(const uint8_t *f);                           /* 0x12A08 */
    uint32_t (*probe)(void);                                      /* 0xD052 */
    void     (*pattern0)(uint32_t a);                             /* 0x9508 */
    void     (*f666)(void);                                       /* 0xF666 */
    void     (*r9792)(uint32_t v);                                /* 0x9792 */
    void     (*notify)(uint32_t v);                               /* 0x13D48 tail */
    uint8_t  (*checksum)(const uint8_t *p, uint32_t n);           /* 0xED00 */
} s2_env_t;

typedef struct { uint8_t ramp[4], mode_req, send_once, step; } s2_gp_t;

/* 0xB082 */
uint32_t sel_state(const s2_env_t *e, uint32_t sel9) {
    if (e->state_nonzero()) return 2;
    if (e->enabled()) return 1;
    return sel9 == 2u ? 3u : 0u;
}
/* 0xB0B0 */
void set_pending(uint8_t *pending, uint32_t v) { *pending = (uint8_t)v; }
/* 0xB0BA */
void clear_block12(const s2_env_t *e, void *t) { e->fill(t, 0, 12); }
/* 0xB0D0: timer callback: if (a1 & 1) bump each of ramp[1..3] (GP+193..195) that is <= 2, return a1 ^ 1. */
uint32_t ramp_step(s2_gp_t *g, uint32_t a1) {
    if (!(a1 & 1u)) return 0;
    for (int i = 1; i < 4; i++) if (g->ramp[i] <= 2u) g->ramp[i]++;
    return a1 ^ 1u;
}
/* 0xB0FC */
void ramp_init(const s2_env_t *e, s2_gp_t *g) {
    e->fill(g->ramp, 0, 4);
    g->ramp[1] = 3;
    g->ramp[2] = (uint8_t)771; g->ramp[3] = (uint8_t)(771 >> 8);
    g->ramp[0] = (uint8_t)e->register_cb(0xB0D0);
    e->arm(g->ramp[0], 1, 1600);
}
/* 0xB14A: if armed, clear it, stamp fields in the frame and send. */
void frame_stamp(const s2_env_t *e, s2_gp_t *g, uint8_t *msg) {
    if (!g->send_once) return;
    g->send_once = 0;
    msg[3] = (uint8_t)((msg[3] & ~0x78u) | 0x48u);
    msg[4] |= 4u;
    e->send(msg);
}
/* 0xB176 */
void mode_request(const s2_env_t *e, s2_gp_t *g, uint32_t v) {
    if (e->probe() != 1u) e->pattern0(0);
    else {
        g->mode_req = (uint8_t)v; g->send_once = (uint8_t)v;
        if (!v) e->f666();
        e->r9792(v);
    }
    e->notify(0);
}
/* 0xB1B0 */
uint32_t mode_get(const s2_gp_t *g) { return g->mode_req; }
/* 0xB1B6: step byte with bit7 set -> rewrite frame by step number and send. */
void frame_step(const s2_env_t *e, s2_gp_t *g, uint8_t *msg) {
    if (!(g->step & 0x80u)) return;
    uint32_t st = g->step & 127u;
    g->step = (uint8_t)st;
    if (st <= 1u) msg[3] = (uint8_t)((msg[3] & ~0x1Cu) | ((st & 7u) << 2));
    else if (st == 2u) msg[3] = (uint8_t)((msg[3] & ~0x1Cu) | 0x18u);
    msg[9] = (uint8_t)(msg[9] + 16u);
    msg[10] = e->checksum(msg, 7);
    e->send(msg);
}
