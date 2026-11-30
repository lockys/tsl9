/* Readable C for original v4.1.60 0x17476..0x174EC (image base 0x8000): a flag-field dispatcher on a 16-bit code,
 * sibling of 0x1995C. Each branch performs a distinct provider action and returns the code with a per-branch tag
 * XORed in. Bits are tested in priority order. Offline structural description only.
 *   - bit15 set:  prov108(); if nonzero prov104();                         return 0x8000 ^ code.
 *   - bit0  set:  prov464(); prov460(&0x2000C7AA, [0x2000C7A9], 255, 255); return code ^ 1.
 *   - bit1  set:  0x173EE(1)  (connection teardown);                       return code ^ 2.
 *   - else:       return 0. */
#include <stdint.h>

#define G_A ((volatile uint8_t *)0x2000C7A9u)
#define G_B ((void *)0x2000C7AAu)

typedef struct {
    uint32_t (*prov108)(void);                                              /* provider +108 */
    void (*prov104)(void);                                                  /* provider +104 */
    void (*prov464)(void);                                                  /* provider +464 */
    void (*prov460)(void *dst, uint32_t a1, uint32_t a2, uint32_t a3);      /* provider +460 */
    void (*teardown_173ee)(uint32_t a0);                                    /* 0x173EE */
} fd2_env_t;

uint32_t flag_dispatch2_17476(const fd2_env_t *e, uint32_t code) {
    if (code & 0x8000u) {
        if (e->prov108() != 0)
            e->prov104();
        return 0x8000u ^ code;
    }
    if (code & 1u) {
        e->prov464();
        e->prov460(G_B, *G_A, 255, 255);
        return code ^ 1u;
    }
    if (code & 2u) {
        e->teardown_173ee(1);
        return code ^ 2u;
    }
    return 0;
}
