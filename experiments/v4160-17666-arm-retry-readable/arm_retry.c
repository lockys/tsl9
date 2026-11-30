/* Readable C for original v4.1.60 0x17666..0x1769E (image base 0x8000): notify, then arm the periodic retry once.
 * Entry 0x17666 loads provider slot +88 into a register; the body then:
 *   provider+88(gp[379], 1, 2);        // notify with the stored id and (1, 2)
 *   if (flag != 0) return;             // caller asked not to arm
 *   if (gp[378] != 0) return;          // already armed
 *   0x90B0(&0x176A0);                  // arm the periodic retry handler (reconstructed in v4160-176a0-*)
 *   gp[378] = 1;                       // mark armed
 * The retry address 0x176A0 is PC-relative (auipc 0x17686 + 26). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*prov88)(uint32_t id, uint32_t a1, uint32_t a2);  /* provider +88 */
    void (*c90b0)(void *cb);                                /* 0x90B0 (arm) */
    void *retry_176a0;                                      /* &0x176A0 */
    uint8_t *gp378;                                         /* &gp[378] (armed flag) */
    uint8_t gp379;                                          /* gp[379] (id) */
} ar_env_t;

void arm_retry_17666(const ar_env_t *e, uint32_t flag) {
    e->prov88(e->gp379, 1, 2);
    if (flag != 0)
        return;
    if (*e->gp378 != 0)
        return;              /* already armed */
    e->c90b0(e->retry_176a0);
    *e->gp378 = 1;
}
