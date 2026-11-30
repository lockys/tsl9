/* Readable C for original v4.1.60 0xC7E8..0xC94E (image base 0x8000): two small stateful helpers.
 * Offline structural description only. RAM @0x2000BF24..: BF25 `armed_b`, BF26 `armed_a`, BF27 `seen`, BF28 `rot`, BF29 `hold`,
 * BF30 (buffer for 0xEBAC). cfg[1] selects a rotation modulus. */
#include <stdint.h>

typedef struct {
    uint32_t (*enabled)(void);                                      /* 0x8202 */
    void     (*read_rec)(uint32_t dir, uint32_t idx, uint8_t *buf); /* 0x82A8 */
    void     (*faf8)(uint32_t v);                                   /* 0xFAF8 */
    void     (*fa7c)(const uint8_t *f);                             /* 0xFA7C */
    void     (*flag_set)(uint32_t v);                               /* 0xC7AA */
    void     (*ebac)(uint32_t code, uint32_t a1, void *buf);        /* 0xEBAC */
    void     (*a658)(void);                                         /* 0xA658 */
    void     (*fe6a)(uint32_t v);                                   /* 0xFE6A (tail) */
    void     (*ed36)(uint32_t v);                                   /* 0xED36 (tail) */
} pl_env_t;

typedef struct { uint8_t armed_b, armed_a, seen, rot, hold; } pl_t;     /* BF25..BF29 */

/* 0xC7E8: returns 0/1/2 and sets *out when it returns non-zero. */
uint32_t poll_step(const pl_env_t *e, pl_t *s, uint32_t cfg1, uint8_t *out) {
    if (!s->armed_a) {
        if (!s->armed_b) return 0;
        *out = 1;
        return 1;
    }
    uint32_t a4 = (cfg1 & 3u) ? (cfg1 & 3u) + 1u : 2u;
    s->rot = (uint8_t)((s->rot + 1u) % a4);
    if ((cfg1 & 4u) && !e->enabled()) {
        uint8_t buf[12];
        e->read_rec(1, 8, buf);
        if (buf[2]) { e->faf8((s->rot != 0) + 1u); e->fa7c(buf); }
    }
    uint32_t r = 2;
    if (!s->rot) {
        r = 1;
        if (s->hold) {
            s->hold = (uint8_t)(s->hold - 1u);
            if (!s->hold) e->flag_set(0);
        }
    }
    *out = 1;
    return r;
}

/* 0xC8A2: msg = 12-byte frame. kind = GP+357. */
void poll_frame(const pl_env_t *e, pl_t *s, uint32_t kind, const uint8_t *m, void *bf30) {
    if (!s->seen) s->seen = m[5] ? (uint8_t)(m[6] == 112) : 0;
    if (kind == 6u || (uint8_t)(kind - 9u) <= 1u) {
        if ((uint8_t)((m[6] & 3u) - 1u) <= 1u) { e->a658(); e->fe6a(1); }
        return;
    }
    e->ebac(67u + ((m[4] >> 4) & 3u), 67, bf30);
    if (m[5] & 15u) { e->a658(); e->fe6a(1); }
    e->ed36((m[4] >> 4) & 3u);
}
