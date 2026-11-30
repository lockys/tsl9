/* Readable C for original v4.1.60 0x16858..0x16894 (image base 0x8000): builds a small local buffer
 * {0x00020000 (word), 0x0004 (halfword)} = bytes {0,0,2,0,4,0}, reads the halfword at offset idx*2 (0,2,4 for idx
 * 0,1,2), and tail-calls a provider with (gp[363], hw[, 1600]): provider +556 with length 1600 when `sel` is nonzero,
 * otherwise provider +92. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*prov556)(uint32_t a0, uint32_t hw, uint32_t a2);  /* provider +556 */
    void (*prov92)(uint32_t a0, uint32_t hw);                /* provider +92 */
} fd_env_t;

void finish_dispatch_16858(const fd_env_t *e, uint32_t idx, uint32_t sel, uint8_t gp363) {
    static const uint8_t buf[6] = { 0x00, 0x00, 0x02, 0x00, 0x04, 0x00 };
    uint16_t hw = (uint16_t)(buf[idx * 2] | (buf[idx * 2 + 1] << 8));

    if (sel != 0)
        e->prov556(gp363, hw, 1600);
    else
        e->prov92(gp363, hw);
}
