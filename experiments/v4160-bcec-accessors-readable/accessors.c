/* Readable C for original v4.1.60 0xBCEC..0xBD88 (image base 0x8000): tiny accessors over the BEFC.. / BF0C.. RAM bytes.
 * Offline structural description only. W block: 0x2000BEFC `w0`, BEFD `w1`; X block: BF0C `x0`, BF0D `x1`, BF10 `y0[1]`,
 * BF11 `y1[1]` (arrays of bytes whose addresses are returned), BF12 `z0`, BF13 `z1`. */
#include <stdint.h>

typedef struct {
    uint32_t (*probe)(void);          /* 0xD052 */
    void     (*r171de)(void);         /* 0x171DE */
    void     (*r_f058)(void);         /* 0xF058 */
    void     (*notify)(uint32_t v);   /* 0x13D48 tail */
} ac_env_t;

uint32_t get_w0(const uint8_t *w) { return w[0]; }        /* 0xBCEC */
uint32_t get_w1(const uint8_t *w) { return w[1]; }        /* 0xBCF6 */
void set_w1(uint8_t *w, uint32_t v) { w[1] = (uint8_t)v; }/* 0xBD00 */

/* 0xBD0A: if w1 != v and probe() != 2: refresh and set x0 = 15. */
void w1_check(const ac_env_t *e, const uint8_t *w, uint8_t *x, uint32_t v) {
    if (w[1] == (uint8_t)v) return;
    if (e->probe() == 2u) return;
    e->r171de();
    x[0] = 15;
}
void set_x1_12(uint8_t *x) { x[1] = 12; }                 /* 0xBD3A */
uint8_t *addr_y1(uint8_t *x) { return x + 5; }            /* 0xBD46: &BF11 */
uint8_t *addr_y0(uint8_t *x) { return x + 4; }            /* 0xBD50: &BF10 */
void set_z1(uint8_t *x, uint32_t v) { x[7] = (uint8_t)v; }/* 0xBD5A: BF13 */
uint32_t get_z1(const uint8_t *x) { return x[7]; }        /* 0xBD64 */
void set_z0(const ac_env_t *e, uint8_t *x, uint32_t v) {  /* 0xBD6E */
    x[6] = (uint8_t)v; e->r_f058(); e->notify(0);
}
