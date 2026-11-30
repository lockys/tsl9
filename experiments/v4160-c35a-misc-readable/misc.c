/* Readable C for original v4.1.60 0xC35A..0xC472 (image base 0x8000): small helpers and a frame classifier.
 * Offline structural description only. RAM block @0x2000BEFC (W[0..27]): W[18] BF0E, W[20] BF10, W[22] BF12, W[23] BF13,
 * W[28-4=24] BF14; separate bytes BF18 (`last_k`) and BF1C (ebac buffer). */
#include <stdint.h>

typedef struct {
    void (*ef76)(uint32_t v);                                       /* 0xEF76 */
    void (*set_z0)(uint32_t v);                                     /* 0xBD6E */
    void (*profile_set)(uint32_t idx);                              /* 0x9454 tail */
    void (*fill)(void *dst, uint32_t v, uint32_t n);                /* *(0x40048) tail */
    void (*ebac)(uint32_t code, uint32_t a1, void *buf);            /* 0xEBAC */
    void (*e220)(uint32_t a, uint32_t b, uint32_t c);               /* 0xE220 */
    void (*changed)(void);                                          /* 0x13C4E tail */
} mc_env_t;

uint32_t get_bf12(const uint8_t *w) { return w[22]; }               /* 0xC35A */

/* 0xC364 */
void reset_flags(const mc_env_t *e, uint8_t *w) {
    if (w[20]) e->ef76(0);
    if (w[22]) e->set_z0(0);
    if (w[23]) w[23] = 0;
}
/* 0xC3AC */
void set_bf0e_50(const mc_env_t *e, uint8_t *w) { w[18] = 50; e->profile_set(1); }
/* 0xC3BE */
void clear_w28(const mc_env_t *e, void *w) { e->fill(w, 0, 28); }

/* 0xC3D4: classify msg[4], msg[5] into a code (70..74), report it, and signal changes in msg[3]&3. */
void classify_small(const mc_env_t *e, uint8_t *last_k, void *ebuf, const uint8_t *m) {
    uint32_t code;
    if (m[4] & 64u) code = 71;
    else if (m[4] & 128u) code = 72;
    else if (m[5] & 1u) code = 73;
    else code = (m[5] & 2u) ? 74u : 70u;
    e->ebac(code, 70, ebuf);
    uint32_t k = m[3] & 3u;
    if (*last_k == k) return;
    *last_k = (uint8_t)k;
    e->e220(k == 1u ? 78u : 79u, 1, 0);
    e->changed();
}
/* 0xC462 */
uint32_t last_k_is_1(const uint8_t *last_k) { return *last_k == 1u; }
