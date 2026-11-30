/* Readable C for original v4.1.60 0x171DE..0x172B4 (image base 0x8000): compute a (randomised) connection interval
 * from a type field and notify the provider. struct = *(gp+84). Offline structural description only.
 *   if (0x8440() == 0) return;                         // not connected / nothing to do
 *   type = struct[3] & 15;
 *   if (type == 15) {                                  // special type: gated by extra checks
 *       if (0xABF2() != 0) {
 *           if ((struct[8] & 16) == 0) return;
 *           if (0x9FC2() == 0) return;
 *       }
 *       s0 = 1;                                        // effective type for the special case
 *   } else s0 = type;
 *   r = provider+56();                                 // entropy source
 *   // per-type base interval and modulus:
 *   //   s0<=1 -> base=2000, mod=1001 ;  s0==2 -> base=3000, mod=2001 ;  s0>=3 -> base=(s0-2)*5000, mod=5001
 *   if (struct[4] & 1) base += r % mod;                // randomise within the window
 *   interval = base * 1000 / 625;                      // scale to timer ticks
 *   provider+88(gp[365], 1, interval);                 // program the interval
 *   provider+88(gp[365], 2, 80);                       // and a fixed 80 (tail)
 */
#include <stdint.h>

typedef struct {
    uint32_t (*c8440)(void);                                 /* 0x8440 */
    uint32_t (*cabf2)(void);                                 /* 0xABF2 */
    uint32_t (*c9fc2)(void);                                 /* 0x9FC2 */
    uint32_t (*prov56)(void);                                /* provider +56 (entropy) */
    void (*prov88)(uint32_t id, uint32_t sel, uint32_t val); /* provider +88 */
    const uint8_t *st;                                       /* *(gp+84) */
    uint8_t gp365;                                           /* gp[365] */
} in_env_t;

void interval_notify_171de(const in_env_t *e) {
    if (e->c8440() == 0)
        return;

    uint32_t type = e->st[3] & 15u;
    uint32_t s0;
    if (type == 15) {
        if (e->cabf2() != 0) {
            if ((e->st[8] & 16u) == 0)
                return;
            if (e->c9fc2() == 0)
                return;
        }
        s0 = 1;
    } else {
        s0 = type;
    }

    uint32_t r = e->prov56();

    uint32_t base, mod;
    if (s0 <= 1)       { base = 2000; mod = 1001; }
    else if (s0 == 2)  { base = 3000; mod = 2001; }
    else               { base = (s0 - 2) * 5000; mod = 5001; }

    if (e->st[4] & 1u)
        base += r % mod;

    uint32_t interval = (base * 1000u) / 625u;

    e->prov88(e->gp365, 1, interval);
    e->prov88(e->gp365, 2, 80);
}
