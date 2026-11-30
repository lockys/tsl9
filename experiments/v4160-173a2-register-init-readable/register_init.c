/* Readable C for original v4.1.60 0x173A2..0x173EC (image base 0x8000): a handler-registration init. It:
 *   1. calls provider +72 (fill/init) on the 20-byte region at gp[364] with (value 0, count 1);
 *   2. registers a handler at 0x172B6 via provider +128, storing the returned id byte in gp[365];
 *   3. reads a status flag ( (*(gp+84))[6] & 1 ); if set, tail-calls 0x17344(1, 0), otherwise returns.
 * The handler address 0x172B6 is formed by a PC-relative auipc/addi pair (auipc PC 0x173BC - 262 = 0x172B6).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*prov72)(void *region, uint32_t value, uint32_t count);  /* provider +72 (fill) */
    uint32_t (*prov128)(void *handler);                            /* provider +128 (register) */
    void (*call_17344)(uint32_t a0, uint32_t a1);                  /* 0x17344 (tail) */
    void *handler_172b6;                                           /* &0x172B6 */
    uint8_t *gp364;                                                /* &gp[364] */
    uint8_t *gp365;                                                /* &gp[365] */
    const uint8_t *const *gp84;                                    /* &gp[84]: *gp84 -> status struct */
} ri_env_t;

void register_init_173a2(const ri_env_t *e) {
    e->prov72(e->gp364, 0, 1);
    *e->gp365 = (uint8_t)e->prov128(e->handler_172b6);
    if ((*e->gp84)[6] & 1u)
        e->call_17344(1, 0);
}
