/* Readable C for original v4.1.60 0x17320..0x17342 (image base 0x8000): if 0x8440() is nonzero, tail-calls provider
 * slot +80 with (gp[365], 1); otherwise returns. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*q_8440)(void);              /* 0x8440 */
    void (*prov80)(uint32_t a0, uint32_t a1);  /* provider +80 */
} cn_env_t;

void cond_notify_17320(const cn_env_t *e, uint8_t gp365) {
    if (e->q_8440() != 0)
        e->prov80(gp365, 1);
}
