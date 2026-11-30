/* Readable C for original v4.1.60 0xBD88..0xC35A (image base 0x8000): per-frame update of a received 12-byte frame.
 * Offline structural description only. Control flow follows the original (including three jump tables), so labels carry
 * the original addresses. R = RAM bytes starting at 0x2000BEFC (R[1] BEFD, R[16] BF0C, R[17] BF0D, R[18] BF0E, R[19] BF0F,
 * R[20] BF10, R[21] BF11, R[22] BF12, R[23] BF13, R[24] BF14). `kind` = GP+357, `alt` = GP+354. */
#include <stdint.h>

typedef struct {
    void     (*set_z0)(uint32_t v);                               /* 0xBD6E */
    uint32_t (*metric)(void);                                     /* 0x10402 */
    uint32_t (*ef6c)(void);                                       /* 0xEF6C */
    uint32_t (*b6a8)(void);                                       /* 0xB6A8 */
    void     (*f016)(uint32_t a, uint32_t b);                     /* 0xF016 */
    uint32_t (*c7e8)(uint8_t *out);                               /* 0xC7E8 */
    uint32_t (*cd44)(void);                                       /* 0xCD44 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*a204)(uint32_t v);                                 /* 0xA204 */
    void     (*send)(const uint8_t *f);                           /* 0x12A08 */
} fu_env_t;

#define SETM(b, mask, val) ((uint8_t)(((b) & ~(uint32_t)(mask)) | (uint32_t)(val)))

void frame_update(const fu_env_t *e, uint8_t *R, const uint8_t *cfg, uint32_t kind, uint32_t alt,
                  uint32_t ca, uint32_t cb, uint8_t *m) {
    uint8_t changed = 0;
    uint32_t s1 = m[3] & 3u, a4 = 0, idx;
    if (s1 == 1u) goto k1;
    if (s1 != 0u) goto finish;
    {   /* ---- k == 0 ---- */
        uint32_t s2 = cfg[10];
        if (s2 & 2u) { uint32_t v = m[9]; if ((v & 15u) == 9u) { m[9] = SETM(v, 3, 2); changed = 1; } }
        if (s2 & 8u) {
            uint32_t b10 = m[10];
            if ((b10 & 3u) == 2u) { uint32_t v = m[9]; if ((v & 48u) == 16u) { m[9] = SETM(v, 48, 32); changed = 1; } }
            if ((m[9] & 192u) == 128u && (b10 & 192u) == 64u) { m[10] = SETM(m[10], 192, 128); changed = 1; }
        }
        if (!R[19]) goto bf5a;
        if (!(m[3] & 4u)) { R[19] = 0; if (R[22]) e->set_z0(0); goto bea4; }
        if (R[19] > 5u) goto bf1a;
        R[19] = (uint8_t)(R[19] + 1u);
        if (R[19] <= 5u) goto beec;
        if (cfg[3] & 32u) { e->set_z0(1); goto bea4; }
        goto bea4;
    beec:
        if (!(s2 & 48u)) goto bea4;
        if ((int32_t)(((cfg[10] >> 4) & 3u) * 10u) < (int32_t)e->metric()) goto bea4;
        m[3] = SETM(m[3], 4, 0);
        goto bf3a;
    bf1a:
        if (!R[22]) goto bea4;
    bf24:
        m[3] = SETM(m[3], 4, (e->ef6c() & 1u) << 2);
    bf3a:
        changed = 1;
        goto bea4;
    bf5a:
        if (R[21] || R[20] || R[22]) goto bf24;
        if (!(m[3] & 4u) || e->b6a8()) {
            if (R[23]) { m[3] = (uint8_t)(m[3] | 4u); goto bf3a; }
            goto bea4;
        }
        R[19] = 1;
        if (!(s2 & 48u)) goto bea4;
        if ((int32_t)(((cfg[10] >> 4) & 3u) * 10u) < (int32_t)e->metric()) goto bea4;
        e->f016((cfg[10] >> 6) + 1u, 1);
        m[3] = SETM(m[3], 4, 0);
        changed = 1;
    bea4:
        if (R[16] != 15u) goto finish;
        if ((uint8_t)(kind - 7u) > 1u) goto finish;
        R[16] = 0; changed = 1; R[1] ^= 1u; m[6] = SETM(m[6], 192, 128);
        goto finish;
    }
k1:
    if (R[17]) { changed = (uint8_t)s1; R[17] = (uint8_t)(R[17] - 1u); m[3] = SETM(m[3], 96, 64); }
    if (R[18]) { R[18] = (uint8_t)(R[18] - 1u); m[3] = SETM(m[3], 96, 64); m[4] = SETM(m[4], 48, 32); changed = 1; }
    if (alt) {
        uint32_t r = e->c7e8(&changed);
        if (r) {
            if ((uint8_t)(kind - 7u) > 1u) { s1 = (r == 1u) ? 2u : 1u; m[8] = (uint8_t)((s1 << 6) | (m[8] & 63u)); }
            else m[9] = SETM(m[9], 16, (r == 1u) << 4);
            if (e->cd44()) e->timer_start(0xB5F6u, 0, 50, 0);
        }
        if (R[24]) {
            R[24] = 0;
            if ((cfg[7] & 48u) == 32u && (uint8_t)(kind - 1u) > 1u && (ca & 2u) && (cb & 48u) == 48u) {
                if ((uint8_t)(kind - 7u) > 1u) { m[8] = SETM(m[8], 192, 128); changed = 1; }
                else { m[9] = (uint8_t)(m[9] | 16u); changed = 1; }
            }
        }
    }
    if (!R[16]) goto c2b8;
    idx = (uint8_t)(R[16] - 1u);
    a4 = kind;
    if (idx > 17u) goto c194;
    switch (idx) {
    case 0:  m[5] = SETM(m[5], 63, 1); break;
    case 1:  m[3] = SETM(m[3], 24, 16); break;
    case 2:  m[5] = (uint8_t)(m[5] | 63u); break;
    case 3:  m[4] = SETM(m[4], 192, 128); break;
    case 4:  m[3] = SETM(m[3], 96, 64); break;
    case 8:  m[6] = SETM(m[6], 63, 1); break;
    case 9:  m[4] = SETM(m[4], 12, 8); break;
    case 10: m[6] = (uint8_t)(m[6] | 63u); break;
    case 11: m[4] = SETM(m[4], 3, 2); break;
    case 12: m[4] = SETM(m[4], 48, 32); break;
    case 16: m[6] = SETM(m[6], 63, 5); break;
    case 17: m[6] = SETM(m[6], 63, 59); break;
    case 14:
        if ((uint8_t)(kind - 7u) <= 1u) { a4 = 0; goto c19c; }
        R[1] ^= 1u; m[9] = SETM(m[9], 12, 8);
        goto c27a;
    default: break;
    }
c194:
    if ((uint8_t)(kind - 7u) > 1u) goto c27a;
    a4 = 1;
c19c:
    idx = (uint8_t)(R[16] - 6u);
    if (idx > 10u) goto c2b6;
    switch (idx) {
    case 0:  m[9] = (uint8_t)(m[9] | 1u); break;
    case 1:  m[9] = (uint8_t)(m[9] | 4u); break;
    case 2:  m[9] = (uint8_t)(m[9] | 16u); break;
    case 8:  m[9] = (uint8_t)(m[9] | 64u); break;
    case 10: m[8] = (uint8_t)(m[8] | 64u); m[10] = (uint8_t)(m[10] | 96u); break;
    default: break;
    }
c2b6:
    if (a4) goto c308;
c2b8:
    e->a204(0);
    goto finish;
c27a:
    if (((a4 - 5u) & 250u) != 0u) goto c308;
    idx = (uint8_t)(R[16] - 6u);
    if (idx > 10u) goto c308;
    switch (idx) {
    case 0:  m[6] = SETM(m[6], 192, 128); break;
    case 1:  m[8] = SETM(m[8], 48, 32); break;
    case 2:  m[8] = SETM(m[8], 192, 128); break;
    case 8:  m[9] = SETM(m[9], 3, 2); break;
    case 10: m[5] = SETM(m[5], 192, 128); break;
    default: break;
    }
c308:
    R[16] = 0; changed = 1;
    goto c2b8;
finish:
    if (changed) e->send(m);
}
