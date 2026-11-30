/* Readable C for original v4.1.60 0xD956..0xDAC8 (image base 0x8000): tracker for four 2-valued slots with on/off events.
 * Offline structural description only. RAM: BF6A..BF6D four slot bytes (0xD76C tests "all == 2"), BF68 `bit`,
 * GP+257 `active`. cfg[6]: bit4 enables the 0xFE1C output, bit7 selects extra gating. */
#include <stdint.h>

typedef struct {
    void     (*changed)(void);                                      /* 0x13C4E */
    uint32_t (*all_two)(void);                                      /* 0xD76C */
    uint32_t (*probe)(void);                                        /* 0xD052 */
    void     (*out)(uint32_t v);                                    /* 0xFE1C */
    void     (*event)(uint32_t code);                               /* 0x167A6 */
    void     (*timeout_cb)(uint32_t v);                             /* 0xB254 tail */
} qd_env_t;

/* 0xD956: pa/pb = two bytes tracking the same value v (only v = 1 or 2 are acted on). q = the four slot bytes. */
void quad_update(const qd_env_t *e, uint8_t *pa, uint8_t *pb, uint32_t v, const uint8_t q[4], uint8_t *active, uint32_t cfg6) {
    if (*pa != (uint8_t)v) *pa = (uint8_t)v;
    if ((uint8_t)(v - 1u) > 1u) return;
    if (*pb != (uint8_t)v) { *pb = (uint8_t)v; e->changed(); }
    if (e->all_two()) {                                   /* everything back to 2: end */
        if (!*active) return;
        *active = 0;
        if ((cfg6 & 16u) && !((cfg6 & 128u) && e->probe() == 2u)) e->out(0);
        e->event(105);
        return;
    }
    if (q[0] == 1u || q[2] == 1u || q[1] == 1u || q[3] == 1u) {   /* any slot at 1: begin */
        if (*active) return;
        *active = 1;
        if (cfg6 & 16u) e->out(1);
        e->event(104);
        e->timeout_cb(0);
    }
}

/* 0xDA36 */
void quad_out(const qd_env_t *e, uint32_t cfg6, uint32_t on) {
    if (!(cfg6 & 128u)) return;
    if (on) { e->out(1); return; }
    if (!(cfg6 & 16u) || e->all_two()) e->out(0);
}

/* 0xDA74: msg[3] low 3 bits 0 and field (msg[3]>>3)&15 in 1..4 -> bit = (field != 2). */
void bit_from_frame(const qd_env_t *e, uint8_t *bit, const uint8_t *m) {
    if (m[3] & 7u) return;
    uint32_t f = (m[3] >> 3) & 15u;
    if (f - 1u > 3u) return;
    uint32_t b = (f != 2u);
    if (*bit == b) return;
    *bit = (uint8_t)b;
    e->changed();
    e->event((*bit == 0u) + 196u);
}
