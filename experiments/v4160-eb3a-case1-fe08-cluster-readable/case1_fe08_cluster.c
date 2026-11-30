/* Readable C for original v4.1.60 0xE220 case 1 (0xEB3A) and 0xFE08 (image base 0x8000).
 * Offline structural description only.
 *
 *   0xEB3A (0xE220 case 1): tail sub_155d0(255);
 *   0xFE08(): r = sub_a9de(); tail sub_fdf6(r == 0 ? 1 : 0);
 */
#include <stdint.h>

typedef struct {
    void (*sub_155d0)(uint32_t a);    /* 0x155D0 */
    uint32_t (*sub_a9de)(void);       /* 0xA9DE */
    void (*sub_fdf6)(uint32_t a);     /* 0xFDF6 */
} env_t;

void e220_case1_eb3a(const env_t *e) {
    e->sub_155d0(255);   /* tail */
}

void thunk_fe08(const env_t *e) {
    uint32_t r = e->sub_a9de();
    e->sub_fdf6(r == 0u ? 1u : 0u);   /* tail */
}
