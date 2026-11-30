/* Readable C for original v4.1.60 0xB5C6..0xB730 (image base 0x8000): small helpers around the field-sync state.
 * Offline structural description only. U block @0x2000BEEC (a_cur,a_want,b_cur,b_want...), V block @0x2000BF00:
 * +0 poll_a, +1 poll_b, +12 code. Source bytes at 0x2000C233 / 0x2000C234. */
#include <stdint.h>

typedef struct {
    void     (*fill)(void *dst, uint32_t v, uint32_t n);          /* *(0x40048) */
    void     (*read_rec)(uint32_t dir, uint32_t idx, uint8_t *buf); /* 0x82A8 */
    uint32_t (*c7e8)(uint8_t *out);                               /* 0xC7E8 */
    void     (*send)(const uint8_t *f);                           /* 0x12A08 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*r171de)(void);                                     /* 0x171DE */
    void     (*r9fc8)(void);                                      /* 0x9FC8 */
} ms_env_t;

typedef struct { uint8_t a_cur, a_want, b_cur, b_want; } ms_u_t;

/* 0xB5C6: copy the "current" fields over the "wanted" ones. */
void u_commit(ms_u_t *u) { u->b_want = u->b_cur; u->a_want = u->a_cur; }
/* 0xB5E0 */
void u_clear(const ms_env_t *e, void *u16) { e->fill(u16, 0, 16); }

/* 0xB5F6: read record 10 into a 12-byte frame, update two fields from c7e8() and send. */
void record_forward(const ms_env_t *e, uint32_t kind) {
    uint8_t f[28];
    uint8_t *fr = f + 4;
    e->read_rec(1, 10, fr);
    if (!fr[2]) return;
    f[3] = 0;
    uint32_t r = e->c7e8(&f[3]);
    if (!r) return;
    if ((uint8_t)(kind - 7u) <= 1u) fr[9] = (uint8_t)((fr[9] & ~16u) | ((r == 1u) << 4));
    else fr[8] = (uint8_t)((fr[8] & 63u) | ((r == 1u ? 2u : 1u) << 6));
    e->send(fr);
}

uint32_t is_mode_a(uint32_t b233) { return (b233 & 96u) == 64u; }   /* 0xB664 */
uint32_t is_mode_b(uint32_t b234) { return (b234 & 48u) == 32u; }   /* 0xB6A8 */

/* 0xB67A / 0xB6BC: sample a condition, remember it, and re-arm a 100-tick poll while it holds. */
void poll_a(const ms_env_t *e, uint8_t *flag, uint32_t b233) {
    *flag = (uint8_t)is_mode_a(b233);
    if (*flag) e->timer_start(0xB67Au, 0, 100, 0);
}
void poll_b(const ms_env_t *e, uint8_t *flag, uint32_t b234) {
    *flag = (uint8_t)is_mode_b(b234);
    if (*flag) e->timer_start(0xB6BCu, 0, 100, 0);
}

/* 0xB6EA: store a code; 0xB6F4: validated code store (1..18) with side calls. */
void code_set(uint8_t *code, uint32_t v) { *code = (uint8_t)v; }
void code_request(const ms_env_t *e, uint8_t *code, uint32_t v) {
    if ((uint8_t)(v - 1u) > 17u) return;
    e->r171de();
    if (v <= 11u || v == 18u) e->r9fc8();
    *code = (uint8_t)v;
}
