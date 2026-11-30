/* Readable C for original v4.1.60 0xD69C..0xD868 (image base 0x8000): a 40-bit packed field store and small code helpers.
 * Offline structural description only. GP+244..250 `f[4]` (u16), GP+252 `pk` (u32) + GP+256 (u32, low byte used),
 * RAM BF6A..BF6D four bytes, BF6E `code`, BF80 `cmd`. */
#include <stdint.h>

typedef struct {
    void     (*changed)(void);                                      /* 0x13C4E tail */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
    void     (*read_rec)(uint32_t dir, uint32_t idx, uint8_t *buf); /* 0x82A8 */
    void     (*send)(const uint8_t *f);                             /* 0x12A08 */
    void     (*r_f82c)(void);                                       /* 0xF82C */
} pk_env_t;

/* 0xD69C: four 10-bit fields from msg[4..9]; store, and pack them into 5 bytes at GP+252. */
void pack_fields(const pk_env_t *e, uint16_t f[4], uint32_t *w0, uint32_t *w1, const uint8_t *m) {
    uint32_t v1 = (uint32_t)(m[4] >> 4) | ((uint32_t)(m[5] & 63u) << 4);
    uint32_t v2 = (uint32_t)(m[6] << 2) | (m[5] >> 6);
    uint32_t v3 = ((uint32_t)(m[8] & 3u) << 8) | m[7];
    uint32_t v4 = ((uint32_t)(m[9] & 15u) << 6) | (m[8] >> 2);
    if (f[0] == v1 && f[1] == v2 && f[2] == v3 && f[3] == v4) return;
    f[0] = (uint16_t)v1; f[1] = (uint16_t)v2; f[2] = (uint16_t)v3; f[3] = (uint16_t)v4;
    uint32_t a = (*w0 & 0xFFFFFC00u) | v1;
    a = (a & 0xFFF003FFu) | (v2 << 10);
    a = (a & 0xC00FFFFFu) | (v3 << 20);
    a = ((a << 2) >> 2) | (v4 << 30);
    *w0 = a;
    *w1 = (*w1 & 0xFFFFFF00u) | (v4 >> 2);
    e->changed();
}
uint8_t *addr_pk(uint8_t *gp) { return gp + 252; }                       /* 0xD754 */
void pk_clear(const pk_env_t *e, uint8_t *gp) { e->fill(gp + 252, 0, 5); }   /* 0xD75A */

/* 0xD76C: all four bytes equal 2 */
uint32_t all_two(const uint8_t b[4]) { return b[0] == 2u && b[1] == 2u && b[2] == 2u && b[3] == 2u; }
/* 0xD7A4..0xD7C8 */
void code_20(uint8_t *code) { *code = 20; }
void code_21(uint8_t *code) { *code = 21; }
void code_22(uint8_t *code) { *code = 22; }
void code_23(uint8_t *code) { *code = 23; }

/* 0xD7D4: read record 8, OR a direction bit into byte 3 and send twice. */
void rec_send2(const pk_env_t *e, uint32_t s0) {
    uint8_t f[28];
    uint8_t *r = f + 4;
    e->read_rec(1, 8, r);
    if (!r[2]) return;
    r[3] = (uint8_t)((int8_t)r[3] | (int)((s0 == 0u) + 1u));
    e->send(r);
    e->send(r);
}
/* 0xD810: dispatch on cmd. */
void cmd_dispatch(const pk_env_t *e, uint8_t *cmd, uint8_t *code) {
    uint32_t a = *cmd;
    if (a == 24u) rec_send2(e, 0);
    else if (a > 24u) { if (a == 25u) e->r_f82c(); else if (a == 26u) rec_send2(e, 1); }
    else if ((uint8_t)(a - 1u) <= 18u) *code = (uint8_t)a;
    *cmd = 0;
}
