/* Readable C for original v4.1.60 functions 0xD69C / 0xD754 / 0xD75A (image base 0x8000).
 * 0xD69C unpacks four 10-bit connection-parameter fields from conn[4..9], detects changes against
 * the stored copies (gp[244/246/248/250]), and on change repacks them into gp[252] (and the spill
 * byte of gp[256]) before tail-calling the apply routine 0x13C4E. Offline structural description.
 *
 * Field layout (10-bit each):
 *   f0 = (conn[4] >> 4) | ((conn[5] & 63) << 4)
 *   f1 = (conn[6] << 2) | (conn[5] >> 6)
 *   f2 = ((conn[8] & 3) << 8) | conn[7]
 *   f3 = ((conn[9] & 15) << 6) | (conn[8] >> 2)
 */
#include <stdint.h>

extern uint16_t g_p0, g_p1, g_p2, g_p3;   /* gp[244], gp[246], gp[248], gp[250] */
extern uint32_t g_packed;                 /* gp[252] */
extern uint32_t g_spill;                  /* gp[256] */

typedef struct {
    void (*apply_13c4e)(void);
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} cp_env_t;

void connparam_unpack_d69c(const cp_env_t *e, const uint8_t *conn) {
    uint16_t f0 = (uint16_t)((conn[4] >> 4) | ((conn[5] & 63u) << 4));
    uint16_t f1 = (uint16_t)((conn[6] << 2) | (conn[5] >> 6));
    uint16_t f2 = (uint16_t)(((conn[8] & 3u) << 8) | conn[7]);
    uint16_t f3 = (uint16_t)(((conn[9] & 15u) << 6) | (conn[8] >> 2));

    if (g_p0 == f0 && g_p1 == f1 && g_p2 == f2 && g_p3 == f3) {
        return;   /* unchanged */
    }
    g_p0 = f0; g_p1 = f1; g_p2 = f2; g_p3 = f3;

    g_packed = (uint32_t)f0
             | ((uint32_t)f1 << 10)
             | ((uint32_t)f2 << 20)
             | ((uint32_t)(f3 & 3u) << 30);
    g_spill = (g_spill & ~0xFFu) | ((uint32_t)(f3 >> 2) & 0xFFu);

    e->apply_13c4e();   /* tail */
}

uint8_t *connparam_ptr_d754(void) { return (uint8_t *)&g_packed; }

void connparam_zero_d75a(const cp_env_t *e) {
    e->fill_72(&g_packed, 0, 5);   /* tail: zero the 5-byte packed block at gp[252] */
}
