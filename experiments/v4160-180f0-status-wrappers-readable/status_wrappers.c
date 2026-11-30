/* Readable C for original v4.1.60 0x180F0..0x1810C and 0x18110..0x18118 (image base 0x8000): two thin wrappers that
 * forward into the 0x1802E status dispatcher with fixed trailing arguments (200, 1) / (3, 1).
 *   0x180F0(arg): call 0x1552A(0); then tail-call 0x1802E(arg, 200, 1).
 *   0x18110():    tail-call 0x1802E(0, 3, 1).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*c1552a)(uint32_t a0);                                        /* 0x1552A */
    uint32_t (*c1802e)(uint32_t a0, uint32_t a1, uint32_t a2);          /* 0x1802E */
} sw_env_t;

/* 0x180F0 */
uint32_t status_wrapper_180f0(const sw_env_t *e, uint32_t arg) {
    e->c1552a(0);
    return e->c1802e(arg, 200, 1);
}

/* 0x18110 */
uint32_t status_wrapper_18110(const sw_env_t *e) {
    return e->c1802e(0, 3, 1);
}
