/* Readable C for original v4.1.60 0xB9CE..0xBD8C (image base 0x8000): the "k == 1" half of the frame classifier
 * (msg[3] & 3 == 1). Offline structural description only.
 * It computes a small result code `s1`, performs side calls, then tail-calls 0xEBAC(s1, 0, &0x2000BF04).
 * RAM bytes: GP+200 `pre` (non-zero = use it as the result and skip everything else), 0x2000BF00/BF01 poll flags,
 * 0x2000BEFC `last` (unused here), BEFD `toggle`, BEFE `ka`, BEFF `kb`. */
#include <stdint.h>

typedef struct {
    void     (*a04a)(void);            void (*a658)(void);       void (*a02e)(void);
    void     (*f9f7a)(uint32_t v);     void (*f9fb2)(uint32_t v); void (*f9fc8)(void);
    uint32_t (*b664)(void);            uint32_t (*b6a8)(void);
    void     (*b67a)(uint32_t v);      void (*b6bc)(uint32_t v);
    void     (*event)(uint32_t code);  void (*r181ce)(int32_t v);
    void     (*fe6a)(uint32_t v);      void (*ed36)(uint32_t v);
    void     (*e220)(uint32_t a, uint32_t b, uint32_t c);
    uint32_t (*probe)(void);           /* 0xD052 */
    void     (*finish)(uint32_t code, uint32_t zero, void *buf); /* 0xEBAC tail */
} k1_env_t;

typedef struct { uint8_t poll_a, poll_b; uint8_t last, toggle, ka, kb; } k1_ram_t;   /* BF00,BF01 ; BEFC,BEFD,BEFE,BEFF */

static int32_t sext6(uint32_t v) { return (int32_t)(int8_t)(uint8_t)(v << 2) >> 2; }

void classify_k1(const k1_env_t *e, k1_ram_t *r, const uint8_t *m, uint32_t kind, uint32_t pre, void *bf04) {
    uint32_t s1 = pre;
    if (!s1) {
        uint32_t m3 = m[3], m4 = m[4];
        if ((m4 & 192u) == 128u) s1 = 4;
        else if ((m3 & 24u) == 16u) s1 = 2;
        else {
            int32_t v5 = sext6(m[5]);
            if (v5 != 0) {
                e->a04a(); e->f9f7a(0);
                s1 = v5 < 0 ? 3u : 1u;
                if (!r->poll_a && e->b664()) { e->b67a(0); e->event(v5 < 0 ? 44u : 43u); }
            } else if ((m4 & 3u) == 2u) s1 = 12;
            else if ((m4 & 12u) == 8u) s1 = 10;
            else {
                int32_t v6 = sext6(m[6]);
                if (v6 != 0) {
                    if (v6 < 0) e->f9fc8();
                    if (!r->poll_b && e->b6a8()) { e->b6bc(0); e->event(v6 < 0 ? 46u : 45u); }
                    s1 = v6 < 0 ? 11u : 9u;
                    if (e->b664()) e->r181ce(sext6(m[6]));
                } else {
                    uint32_t m7 = m[7];
                    if (m7 & 64u) s1 = 51;
                    else if (m7 & 128u) s1 = 52;
                    else if (m7 & 16u) s1 = 53;
                    else if (m7 & 32u) s1 = 54;
                    else if ((m3 & 96u) == 64u) e->f9fb2(0);
                }
            }
        }
        int tail = 1;                                   /* run the ed36 + selector-field tail (0xBA50 / 0xBA5C) */
        uint32_t ed36_arg = (m[9] >> 4) & 1u;
        if ((uint8_t)(kind - 7u) <= 1u) {
            uint32_t w = (uint32_t)(m[8] | (m[9] << 8));
            if (w & 1280u) { e->a658(); e->fe6a(1); }
            else if (m[9] & 16u) s1 = 8;
            else if (m[9] & 64u) s1 = 14;
            else if (w & 64u) e->a02e();
        } else if (((kind - 5u) & 250u) != 0u) {         /* kinds other than 5, 6, 9, 10 */
            uint32_t a = (m[8] >> 1) & 1u;
            if (r->ka != a) { r->ka = (uint8_t)a; if (a) e->e220(5, 2, 2); }
            a = (m[8] >> 2) & 1u;
            if (r->kb != a) { r->kb = (uint8_t)a; if (a) e->e220(13, 2, 2); }
            tail = 0;
        } else {
            uint32_t m8 = m[8];
            ed36_arg = ((m8 & 192u) == 128u);
            if ((m[6] & 192u) == 128u || (m8 & 48u) == 32u) { e->a658(); e->fe6a(1); }
            else if ((m8 & 192u) == 128u) s1 = 8;
            else if ((m[9] & 3u) == 2u) s1 = 14;
            else if ((m[9] & 12u) == 8u) { s1 = 15; if (e->probe() != 2u) r->toggle ^= 1u; }
            else if ((m[5] & 192u) == 128u) e->a02e();
        }
        if (tail) {
            e->ed36(ed36_arg);
            uint32_t a = (m[3] >> 5) & 3u;
            if (r->ka != a) { r->ka = (uint8_t)a; if (a == 2u) s1 = 5; }
            a = (m[4] >> 4) & 3u;
            if (r->kb != a) { r->kb = (uint8_t)a; if (a == 2u) s1 = 13; }
        }
    }
    e->finish(s1, 0, bf04);
}
