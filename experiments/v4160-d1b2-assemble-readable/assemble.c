/* Readable C for original v4.1.60 0xD1B2..0xD3F6 (image base 0x8000): a 3-frame record assembler and small status helpers.
 * Offline structural description only. RAM: BF48 `done`, BF49.. data, BF5C/BF5D `st[2]`, BF5E `pend`, BF5F `flag`; GP+236 `g`. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);          /* *(0x4004C) */
    void (*fill)(void *dst, uint32_t v, uint32_t n);               /* *(0x40048) */
    void (*r12ad0)(uint32_t v);                                    /* 0x12AD0 tail */
    void (*notify)(uint32_t v);                                    /* 0x13D48 */
    void (*send)(const uint8_t *f);                                /* 0x12A08 */
    void (*r9792)(uint32_t v);                                     /* 0x9792 */
    void (*event)(uint32_t code);                                  /* 0x167A6 */
} as_env_t;

/* 0xD1B2: msg[3] = 16/17/18 select the three parts (g = GP+236 is the part counter). `bf48` = BF48. */
void assemble(const as_env_t *e, uint8_t *bf48, uint8_t *g, uint8_t *bf49, uint8_t *bf4c, uint8_t *bf53, const uint8_t *m) {
    if (*bf48) { e->r12ad0(1); return; }
    if (*g == 0u) {
        if (m[3] != 16u) { *g = 0; return; }
        *g = 1;
        e->copy(bf49, m + 8, 3);
        return;
    }
    if (*g == 1u) {
        if (m[3] != 17u) { *g = 0; return; }
        *g = 2;
        e->copy(bf4c, m + 4, 7);
        return;
    }
    if (*g == 2u && m[3] == 18u) {
        *g = 3;
        e->copy(bf53, m + 4, 7);
        *bf48 = 1;
        return;
    }
    *g = 0;
}
/* 0xD272 */
void assemble_clear(const as_env_t *e, void *bf48) { e->fill(bf48, 0, 19); }

/* 0xD288: s = BF5C/BF5D; rom3 = 3 bytes at ROM 0x1A0D8. */
void status_from_frame(const as_env_t *e, uint8_t *s, uint8_t *m, const uint8_t *rom3) {
    uint32_t bit = ((uint32_t)(m[2] | (m[3] << 8)) >> 10) & 1u;
    if (s[1] != bit) { s[1] = (uint8_t)bit; e->notify(0); }
    if (s[0] && !bit) { e->copy(m + 3, rom3, 3); e->send(m); }
}
/* 0xD2EE */
void status_set(const as_env_t *e, uint8_t *s, uint32_t v) {
    s[0] = (uint8_t)v;
    e->r9792((uint32_t)(s[0] | (s[1] << 8)) != 0u);
    e->notify(0);
}
uint32_t status_nonzero(const uint8_t *s) { return (uint32_t)(s[0] | (s[1] << 8)) != 0u; }          /* 0xD314 */
uint32_t status_nonzero2(const uint8_t *s) { return ((uint32_t)(s[0] | (s[1] << 8)) != 0u) << 1; }   /* 0xD322 */

/* 0xD332: bit 14 of msg[2..3] -> flag; event 102/103; refresh status. */
void flag_from_frame(const as_env_t *e, uint8_t *s, uint8_t *flag, const uint8_t *m) {
    uint32_t bit = ((uint32_t)(m[2] | (m[3] << 8)) >> 14) & 1u;
    if (*flag == bit) return;
    *flag = (uint8_t)bit;
    e->event((bit == 0u) + 102u);
    if (s[0] | (s[1] << 8)) status_set(e, s, 0);
    e->notify(0);
}
/* 0xD378: pend selects the 2-bit field of msg[3]; send twice. */
void pend_apply(const as_env_t *e, uint8_t *pend, uint8_t *m) {
    uint32_t a4 = *pend;
    if (!a4) return;
    m[3] = (uint8_t)((m[3] & ~3u) | (a4 & 3u));
    if (a4 == 2u) m[6] = (uint8_t)(m[6] | 0x80u);
    *pend = 0;
    e->send(m);
    e->send(m);
}
/* 0xD3C6 */
void pend_set(const as_env_t *e, uint8_t *pend, uint32_t v) { e->r9792(v); *pend = (uint8_t)((v == 0u) + 1u); }
uint32_t flag_nonzero(const uint8_t *flag) { return *flag != 0u; }                           /* 0xD3E8 */
