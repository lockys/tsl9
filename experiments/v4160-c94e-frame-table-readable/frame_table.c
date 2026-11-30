/* Readable C for original v4.1.60 0xC94E..0xCC54 (image base 0x8000): a frame updater driven by five ROM byte tables.
 * Offline structural description only; control flow kept with the original labels (goto).
 * P = RAM bytes from 0x2000BF24: P[0] flag_a, P[6] pend_hi, P[7] val, P[8] count. *gp227 = GP+227.
 * Tables: T1 @0x19EB8, T2 @0x19EC8 (16 bytes, indexed by a nibble), T5 @0x19EA8, T3 @0x19ED8, T4 @0x1A018 (indexed (idx<<4)+nibble). */
#include <stdint.h>

typedef struct {
    void     (*a02e)(void);                                       /* 0xA02E */
    uint32_t (*c7e8)(uint8_t *out);                               /* 0xC7E8 */
    void     (*send)(const uint8_t *f);                           /* 0x12A08 */
} ft_env_t;

typedef struct { const uint8_t *t1, *t2, *t3, *t4, *t5; } ft_tables_t;

#define SETM(b, mask, val) ((uint8_t)(((b) & ~(uint32_t)(mask)) | (uint32_t)(val)))

static int cfg_gate(const uint8_t *cfg, uint32_t kind, uint32_t ca, uint32_t cb) {
    return (cfg[7] & 48u) == 32u && (uint8_t)(kind - 1u) > 1u && (ca & 2u) && (cb & 48u) == 48u;
}

void frame_table(const ft_env_t *e, const ft_tables_t *t, uint8_t *P, uint8_t *gp227, const uint8_t *cfg,
                 uint32_t kind, uint32_t ca, uint32_t cb, uint8_t *m) {
    uint8_t changed = 0;
    uint32_t a3, a4, a5;
    if (!(kind == 6u || (uint8_t)(kind - 9u) <= 1u)) goto ca00;
    a3 = P[8];
    if (!a3) return;
    a5 = (m[4] + 1u) & 15u;
    m[4] = (uint8_t)a5;
    a4 = P[7];
    if (a4 == 4u || a4 == 2u) goto c9e2;
    if (a4 == 6u || a4 == 8u) goto c9be;
    goto c99a;
c9be:
    m[3] = t->t1[a5]; m[5] = 0xD6; m[6] = 109;
    goto c99a;
c9e2:
    m[3] = t->t2[a5]; m[5] = 0xE2; m[6] = 114;
c99a:
    P[8] = (uint8_t)(a3 - 1u);
    e->send(m);
    return;
ca00:
    if (m[4] & 192u) e->a02e();
    if (P[6]) { m[4] = SETM(m[4], 192, (uint32_t)P[6] << 6); P[6] = 0; changed = 1; }
    if (P[8]) { m[5] = SETM(m[5], 15, P[7] & 15u); P[8] = (uint8_t)(P[8] - 1u); changed = 1; }
    {
        uint32_t r = e->c7e8(&changed);
        if (r) {
            if (cfg_gate(cfg, kind, ca, cb)) { *gp227 = 15; a5 = 1; }
            else { m[4] = SETM(m[4], 48, (r == 1u) << 4); a5 = 0; }
            goto cae4;
        }
    }
    a4 = m[4] & 48u; a5 = *gp227;
    if (a4 != 16u) {
        if (!a5) goto cae2;
        a5 = (a5 + 1u) & 255u;
        if (a5 > 14u) { *gp227 = 0; goto cac8; }
        *gp227 = (uint8_t)a5;
        goto cae2;
    }
    if (a5 > 4u) { if (a5 != 5u) *gp227 = 5; goto cae2; }
    if (cfg_gate(cfg, kind, ca, cb)) { *gp227 = 5; goto cac8; }
cae2:
    a5 = 0; goto cae4;
cac8:
    a5 = 1;
cae4:
    if (P[0]) {
        P[0] = 0;
        if (cfg_gate(cfg, kind, ca, cb)) goto cc10;
    }
    if (a5) goto cc10;
    if (!changed) return;
    {
        uint32_t nib = (m[4] + 1u) & 15u;
        m[4] = SETM(m[4], 15, nib);
        uint32_t hi = m[4] & 192u, mid = m[4] & 48u;
        if (hi) m[3] = t->t4[((((uint32_t)m[4] >> 6) + (mid ? 3u : 0u)) << 4) + nib];
        else m[3] = t->t3[((((mid ? 10u : 0u) + (m[5] & 15u))) << 4) + nib];
        e->send(m);
        return;
    }
cc10:
    m[4] = SETM(m[4], 48, 32);
    {
        uint32_t nib = (m[4] + 1u) & 15u;
        m[4] = SETM(m[4], 15, nib);
        m[3] = t->t5[nib];
        e->send(m);
    }
}
