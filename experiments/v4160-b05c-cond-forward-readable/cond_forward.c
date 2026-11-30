/* Readable C for original v4.1.60 0xB05C..0xB080 (image base 0x8000): a conditional forwarder. It queries 0x1069E(arg)
 * and, if the result is nonzero, calls 0x820C(2) and tail-calls 0xAE0E(arg); otherwise it returns without doing
 * anything. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*q_1069e)(uint32_t arg);  /* 0x1069E */
    void (*act_820c)(uint32_t a0);      /* 0x820C */
    void (*fwd_ae0e)(uint32_t arg);     /* 0xAE0E (tail) */
} cf_env_t;

void cond_forward_b05c(const cf_env_t *e, uint32_t arg) {
    if (e->q_1069e(arg) == 0)
        return;
    e->act_820c(2);
    e->fwd_ae0e(arg);
}
