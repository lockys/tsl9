/* Readable C for original v4.1.60 0x1995C..0x199E0 (image base 0x8000): a flag-field dispatcher on a 16-bit code.
 * The argument `code` is examined bit by bit; each branch performs a distinct provider action and returns a value
 * that XORs a per-branch tag into the original code (so the caller can recover both the tag and the input):
 *   - bit15 set:  call provider +108(); if it returned nonzero, call provider +104(); return 0x8000 ^ code.
 *   - bit0  set:  return code ^ 1 (no side effects).
 *   - bit13 set:  call provider +492(); call 0x197B8 (-> 0x1929A with 3); call provider +88(gp[388],0x2000,0x2EE00);
 *                 return 0x2000 ^ code.
 *   - bit14 set:  call provider +88(gp[388], 0x4000, 1600); return 0x4000 ^ code.
 *   - otherwise:  return 0.
 * Bits are tested in this priority order. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*prov108)(void);                                  /* provider +108 */
    void (*prov104)(void);                                      /* provider +104 */
    void (*prov492)(void);                                      /* provider +492 */
    void (*prov88)(uint32_t a0, uint32_t a1, uint32_t a2);      /* provider +88 */
    void (*call_197b8)(void);                                   /* 0x197B8 -> 0x1929A(3) */
    uint8_t gp388;                                              /* gp[388] byte */
} fd_env_t;

uint32_t flag_dispatch_1995c(const fd_env_t *e, uint32_t code) {
    if (code & 0x8000u) {
        if (e->prov108() != 0)
            e->prov104();
        return 0x8000u ^ code;
    }
    if (code & 1u)
        return code ^ 1u;
    if (code & (1u << 13)) {
        e->prov492();
        e->call_197b8();
        e->prov88(e->gp388, 0x2000u, 0x2EE00u);
        return 0x2000u ^ code;
    }
    if (code & (1u << 14)) {
        e->prov88(e->gp388, 0x4000u, 1600u);
        return 0x4000u ^ code;
    }
    return 0;
}
