/* Readable C for original v4.1.60 0xCD6A..0xCEDC (image base 0x8000): a request handler driven by the byte from 0x81EE and
 * `kind` (GP+357), plus three small helpers. Offline structural description only; flow kept with original labels (goto).
 * RAM: BF2A `q`, BF2B `a`, BF2C `b` (0x2000BF2A..BF2C), buffer BF3C. */
#include <stdint.h>

typedef struct {
    uint32_t (*preset)(void);                                       /* 0x81EE */
    void     (*out)(uint32_t code);                                 /* 0xB6F4 */
    void     (*a658)(void);                                         /* 0xA658 */
    void     (*fe6a)(uint32_t v);                                   /* 0xFE6A (tail) */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
    void     (*ebac)(uint32_t code, uint32_t a1, void *buf);        /* 0xEBAC tail */
} mp_env_t;

/* x = 0xCD6A argument (s0), y = a1 (0, 1, 2 select the direction), a/b point at BF2B/BF2C. */
void mode_pick(const mp_env_t *e, uint8_t *a, uint8_t *b, uint32_t kind, uint32_t x, uint32_t y) {
    uint32_t r = e->preset(), s0 = x, a5;
    if (kind > 10u || !((1630u >> kind) & 1u)) goto cd90;
    *a = 0;
    if (y == 1u) goto ce08;
    if (y == 0u) goto cde8;
    if (y == 2u) goto ce26;
    goto cdbc;
cd90:
    if (y == 1u) goto ce58;
    if (y == 0u) goto ce48;
    if (y == 2u) goto ce7a;
    return;
ce58:
    if (r == y) { if (!s0) return; goto ce68; }
    if (r == 2u) { if (s0) return; goto ce74; }
    if (!s0) goto ce74;
    goto ce68;
ce48:
    if (r == 1u) goto ce84;
    if (r != 2u) return;
ce52:
    e->out(7); s0 = 0; goto ce6a_done;
ce84:
    e->out(6); s0 = 0; goto ce6a_done;
ce7a:
    if (r == 1u) goto ce84;
    if (r == y) goto ce52;
    if (!s0) goto ce74;
ce68:
    e->out(7); goto ce6a_done;
ce74:
    s0 = 1; e->out(6);
ce6a_done:
    if (s0) goto cdd8;
    return;
cdd8:
    e->a658(); e->fe6a(1);
    return;
cde8:
    if (r == 1u) { *a = 6; goto cdbc; }
    if (r == 2u) *a = 2;
    goto cdbc;
ce08:
    if (r == y) { a5 = 4; if (s0) { *a = (uint8_t)a5; goto cdbc; } goto cdbc; }
    if (r == 2u) { a5 = 8; if (!s0) { *a = (uint8_t)a5; goto cdbc; } goto cdbc; }
    *a = s0 ? 4 : 8;
    goto cdbc;
ce26:
    if (r == 1u) { *a = s0 ? 4 : 6; goto cdbc; }
    if (r != y) { *a = s0 ? 4 : 8; goto cdbc; }
    *a = s0 ? 2 : 8;
cdbc:
    if (!*a) return;
    if (((*a - 4u) & 251u) != 0u) { *b = 4; return; }
    *b = 4;
    e->a658(); e->fe6a(1);
}

/* 0xCE88 */
void set_q_or_out(const mp_env_t *e, uint8_t *q, uint32_t kind) {
    if ((uint8_t)(kind - 1u) > 3u) { e->out(16); return; }
    *q = 1;
}
/* 0xCEAA */
void clear20(const mp_env_t *e, void *bf24) { e->fill(bf24, 0, 20); }
/* 0xCEC0 */
void report57(const mp_env_t *e, const uint8_t *m, void *bf3c) { e->ebac(57u + ((m[4] >> 4) & 7u), 57, bf3c); }
