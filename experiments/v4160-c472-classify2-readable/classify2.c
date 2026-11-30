/* Readable C for original v4.1.60 0xC472..0xC67A (image base 0x8000): a second frame classifier (msg[3]&3 selects the half)
 * and a small frame rewrite. Offline structural description only. GP slots: 208 (ebac buffer), 216..218 (tracked slots). */
#include <stdint.h>

typedef struct {
    uint32_t (*update)(uint8_t *slot, uint32_t val, uint32_t id_a, uint32_t id_b, uint32_t two, uint32_t one); /* 0xECA8 */
    void     (*r18232)(uint32_t v);                                 /* 0x18232 */
    void     (*ebac)(uint32_t code, uint32_t zero, void *buf);      /* 0xEBAC tail */
    void     (*send)(const uint8_t *f);                             /* 0x12A08 tail */
} c2_env_t;

/* 0xC472. gp = GP base (slots at GP+216..218, buffer at GP+208); cfg1 = cfg[1]. */
void classify2(const c2_env_t *e, uint8_t *gp, uint32_t cfg1, const uint8_t *m) {
    uint32_t k = m[3] & 3u;
    if (k == 0u) {
        if (e->update(gp + 216, m[8] & 3u, 120, 121, 2, 1) && (cfg1 & 24u) == 8u) {
            if (gp[216] == 1u) e->r18232(5);
            else if (gp[216] == 2u) e->r18232(6);
        }
        e->update(gp + 217, (m[8] >> 2) & 3u, 128, 129, 2, 1);
        e->update(gp + 218, m[8] >> 6, 136, 137, 2, 1);
        return;
    }
    if (k != 1u) return;
    uint32_t a = m[7], b = m[6], code = 0;
    if (a & 12u) code = 19;
    else if (a & 48u) code = 20;
    else if (b & 12u) code = 21;
    else if (b & 48u) code = 22;
    else if (a & 192u) code = 23;
    else if (m[8] & 3u) code = 24;
    else if (b & 192u) code = 25;
    else if (a & 3u) code = 26;
    else {
        uint32_t c3 = m[3], c4 = m[4], c5 = m[5];
        if ((c3 & 12u) == 8u) code = 43;
        else if ((c3 & 48u) == 32u) code = 44;
        else if ((c3 & 192u) == 128u) code = 45;
        else if ((c4 & 3u) == 2u) code = 46;
        else if ((c4 & 12u) == 8u) code = 47;
        else if ((c4 & 48u) == 32u) code = 48;
        else if ((c4 & 192u) == 128u) code = 49;
        else if ((c5 & 3u) == 2u) code = 50;
        else if ((b & 3u) == 2u) code = 31;
        else if ((c5 & 192u) == 128u) code = 32;
        else if ((c5 & 48u) == 32u) code = 33;
        else if ((c5 & 12u) == 8u) code = 34;
    }
    e->ebac(code, 0, gp + 208);
}

/* 0xC60E: k == 0 only. cfg10 = cfg[10]; sel = byte at 0x2000C22E. */
void rewrite_k0(const c2_env_t *e, uint32_t cfg10, uint32_t sel, uint8_t *m) {
    if (m[3] & 3u) return;
    int changed = 0;
    if ((cfg10 & 4u) && (m[8] & 15u) == 9u) { m[8] = (uint8_t)((m[8] & ~3u) | 2u); changed = 1; }
    if ((cfg10 & 8u) && (sel & 12u) == 8u && (m[8] & 192u) == 64u) {
        m[8] = (uint8_t)((m[8] & 63u) | 128u);
        e->send(m);
        return;
    }
    if (changed) e->send(m);
}
