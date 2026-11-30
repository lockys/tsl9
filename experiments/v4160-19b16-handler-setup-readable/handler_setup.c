/* Readable C for original v4.1.60 0x19B16..0x19B54 (image base 0x8000): registers the flag-field dispatcher as a
 * handler, runs the subsystem init, then hands off. Concretely it:
 *   1. calls provider +128 with a code pointer to 0x1995C (the flag-field dispatcher reconstructed separately),
 *      storing the returned handler id as a byte in gp[388];
 *   2. calls the init routine 0x19B56;
 *   3. tail-calls provider +88 with (gp[388], 0x2000, 0x2EE00).
 * The dispatcher address is formed by a PC-relative auipc/addi pair (auipc PC 0x19B26 - 458 = 0x1995C).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*prov128)(void *handler);                    /* provider +128: register handler, returns id */
    void (*init_19b56)(void);                              /* 0x19B56 subsystem init */
    void (*prov88)(uint32_t a0, uint32_t a1, uint32_t a2); /* provider +88 (tail) */
    void *flag_dispatch_1995c;                             /* &0x1995C */
    uint8_t *gp388;                                        /* &gp[388] */
} hs_env_t;

void handler_setup_19b16(const hs_env_t *e) {
    *e->gp388 = (uint8_t)e->prov128(e->flag_dispatch_1995c);
    e->init_19b56();
    e->prov88(*e->gp388, 0x2000u, 0x2EE00u);
}
