/* Readable C for original v4.1.60 0x17344..0x173A0 (image base 0x8000): a connection-state (re)init / scheduler.
 * Given (state, notify):
 *   - If state != 0, first call 0x81AA(); if it returns 0, return 0 immediately (nothing to do).
 *   - Common body: store gp[364] = (byte)state; call 0x171DE(); if notify != 0, call 0x9792(state).
 *   - If state != 0, return (the body only recorded/notified).
 *   - If state == 0, arm the idle path: call provider +92(gp[365], 1), schedule callback 0x13D48 after 20 ticks via
 *     0x9124(0x13D48, 0, 20, 0), then tail-call 0x1061C() returning 0.
 * The callback pointer 0x13D48 is formed by a PC-relative auipc/addi pair. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*c81aa)(void);                                          /* 0x81AA */
    uint32_t (*c171de)(void);                                         /* 0x171DE */
    uint32_t (*c9792)(uint32_t state);                               /* 0x9792 */
    void (*prov92)(uint32_t a0, uint32_t a1);                        /* provider +92 */
    void (*c9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3);/* 0x9124 scheduler */
    uint32_t (*c1061c)(void);                                        /* 0x1061C (tail) */
    void *cb_13d48;                                                  /* &0x13D48 */
    uint8_t *gp364;                                                  /* &gp[364] */
    uint8_t gp365;                                                   /* gp[365] */
} csi_env_t;

uint32_t conn_state_init_17344(const csi_env_t *e, uint32_t state, uint32_t notify) {
    if (state != 0) {
        if (e->c81aa() == 0)
            return 0;   /* guard failed: nothing to do */
    }

    *e->gp364 = (uint8_t)state;
    uint32_t last = e->c171de();
    if (notify != 0)
        last = e->c9792(state);

    if (state != 0)
        return last;    /* non-idle: body only */

    /* state == 0: arm the idle path */
    e->prov92(e->gp365, 1);
    e->c9124(e->cb_13d48, 0, 20, 0);
    return e->c1061c();
}
