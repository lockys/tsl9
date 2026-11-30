/* Readable C for original v4.1.60 0xCC54..0xCD6A (image base 0x8000): small flag helpers around the poll/frame state at
 * 0x2000BF24 (P[0]..). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*enabled)(void);                                      /* 0x8202 */
    void     (*flag_set)(uint32_t v);                               /* 0xC7AA */
    void     (*r9792)(uint32_t v);                                  /* 0x9792 */
    void     (*notify)(uint32_t v);                                 /* 0x13D48 tail */
    void     (*f688)(uint32_t a, uint32_t b);                       /* 0xF688 tail */
} s3_env_t;


void set_p0(uint8_t *P) { P[0] = 1; }                                /* 0xCC54 */
void set_p2_768(uint8_t *P) { P[2] = 1; P[4] = (uint8_t)768; P[5] = (uint8_t)(768 >> 8); }   /* 0xCC60: u16 @BF28 = 768 */
void set_p1(uint8_t *P, uint32_t v) { P[1] = (uint8_t)v; }           /* 0xCC78 */
uint32_t get_p1(const uint8_t *P) { return P[1]; }                   /* 0xCC82 */

/* 0xCC8C: reset hold, clear the armed flag, optionally refresh, then notify. */
void reset_all(const s3_env_t *e, uint8_t *P, uint32_t v, uint32_t refresh) {
    P[5] = 0;
    e->flag_set(v);
    if (!v) P[1] = 0;
    if (refresh) e->r9792(v);
    e->notify(0);
}

/* 0xCCC2 */
void maybe_reset(const s3_env_t *e, uint8_t *P) {
    if (P[2]) { reset_all(e, P, 0, 0); e->f688(0, 0); return; }
    if (P[1]) P[1] = 0;
}

/* 0xCCF6 */
void toggle_p1(const s3_env_t *e, uint8_t *P, uint32_t cfg7, uint32_t kind) {
    if (!e->enabled()) { maybe_reset(e, P); return; }
    if ((cfg7 & 48u) == 16u && (uint8_t)(kind - 1u) <= 3u) P[1] ^= 1u;
}

uint32_t get_p2(const uint8_t *P) { return P[2]; }                   /* 0xCD44 */
uint32_t get_p3(const uint8_t *P) { return P[3]; }                   /* 0xCD4E */
void set_p7_p8(uint8_t *P, uint32_t a, uint32_t b) { P[7] = (uint8_t)a; P[8] = (uint8_t)b; }   /* 0xCD58 */
