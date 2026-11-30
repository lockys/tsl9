/* Readable C for original v4.1.60 0xB402..0xB5C4 (image base 0x8000): keeps two 2/3-bit fields of a 12-byte frame in
 * sync with stored values and sends the frame when it changed. Offline structural description only.
 * U block @0x2000BEEC: +0 a_cur, +1 a_want, +2 b_cur, +3 b_want, +4 deadline (u32). GP+357 kind, cfg[96]. */
#include <stdint.h>

typedef struct {
    void     (*notify)(uint32_t v);                               /* 0x13D48 */
    uint32_t (*now)(void);                                        /* 0x81B0 */
    uint32_t (*gate_a)(void);                                     /* 0xF65C */
    uint32_t (*gate_b)(void);                                     /* 0xD3E8 */
    void     (*timeout_cb)(uint32_t a);                           /* 0xB254 */
    void     (*send)(const uint8_t *f);                           /* 0x12A08 tail */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*r9792)(uint32_t v);                                /* 0x9792 */
} fs_env_t;

typedef struct { uint8_t a_cur, a_want, b_cur, b_want; uint32_t deadline; } fs_t;

/* 0xB402: kind 3 only. */
void field_sync(const fs_env_t *e, fs_t *s, uint32_t kind, uint8_t *m) {
    if (kind != 3u) return;
    uint32_t b = m[6] >> 5;
    if (s->b_cur != b) { s->b_cur = (uint8_t)b; s->b_want = (uint8_t)b; e->notify(0); }
    uint32_t changed = 0;
    if (s->b_cur != s->b_want) { m[6] = (uint8_t)((m[6] & 31u) | (s->b_want << 5)); changed = 1; }
    uint32_t a = (m[5] >> 4) & 3u;
    if (s->a_cur != a) { s->a_cur = (uint8_t)a; s->a_want = (uint8_t)a; }
    if (s->a_cur != s->a_want) { m[5] = (uint8_t)((m[5] & ~0x30u) | ((s->a_want & 3u) << 4)); changed = 1; }
    if (s->deadline) {
        if (e->now() < s->deadline && !e->gate_a() && !e->gate_b()) {
            uint32_t f6 = m[6];
            if (((((f6 & 28u) - 4u) & 248u)) != 0u) {
                m[5] = 101; m[6] = (uint8_t)((f6 & ~28u) | 4u);
                e->send(m);
                return;
            }
        }
        e->timeout_cb(0);
    }
    if (changed) e->send(m);
}

/* 0xB520 */
void timeout_schedule(const fs_env_t *e, uint32_t cfg96, uint32_t kind) {
    if (!(cfg96 & 192u)) return;
    if ((uint8_t)(kind - 1u) > 3u) return;
    if (e->gate_a() || e->gate_b()) return;
    e->timer_start(0xB29Au, 0, 3000, 0);
}
/* 0xB572 */
void set_a_from(const fs_env_t *e, fs_t *s, uint32_t v) { s->a_want = (uint8_t)((v == 0) + 1u); e->r9792(v); }
/* 0xB584 */
uint32_t a_is_1(const fs_t *s) { return (uint8_t)(s->a_want - 1u) == 0; }
/* 0xB594 */
void set_b_from(const fs_env_t *e, fs_t *s, uint32_t v) { s->b_want = (uint8_t)(v ? 4u : 1u); e->r9792(v); e->notify(0); }
/* 0xB5B4 */
uint32_t b_not_small(const fs_t *s) { return (s->b_want < 2u) ^ 1u; }
