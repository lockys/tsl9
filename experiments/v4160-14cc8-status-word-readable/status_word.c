/* Readable C for original v4.1.60 0x14CC8..0x14D2C (image base 0x8000): builds the 32-bit status word returned to the
 * opcode-193 handler. It polls 0x821E(0/1/2) and 0x829E(), and reads the 6-byte field at gp[352..357], packing them:
 *   bit31 = 0x821E(0), bit30 = 0x821E(1), bit29 = 0x821E(2),
 *   bits >=16 = 0x829E() << 16,
 *   gp352[5]<<8 | gp352[2]<<3 | gp352[3] | gp352[0]<<2 | gp352[1]<<1  (OR-combined into the low bits).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*q821e)(uint32_t idx);   /* 0x821E */
    uint32_t (*q829e)(void);           /* 0x829E */
} sw_env_t;

/* gp352 points at gp[352]; gp352[0..5] are used. */
uint32_t status_word(const sw_env_t *e, const uint8_t *gp352) {
    uint32_t b0 = e->q821e(0);
    uint32_t b1 = e->q821e(1);
    uint32_t b2 = e->q821e(2);
    uint32_t hi = e->q829e();

    uint32_t s = (gp352[5] << 8) | (gp352[2] << 3);
    s |= gp352[3];
    s |= (uint32_t)gp352[0] << 2;
    s |= (uint32_t)gp352[1] << 1;
    s |= hi << 16;

    uint32_t out = (b2 << 29) | (b0 << 31) | (b1 << 30);
    out |= s;
    return out;
}
