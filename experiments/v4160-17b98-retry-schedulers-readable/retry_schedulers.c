/* Readable C for original v4.1.60 retry-subsystem schedulers/getters near 0x17B98 (image base 0x8000). All callback
 * addresses are PC-relative. Offline structural description only.
 *   0x17B98(): gp[377] = 0; schedule 0x176A0 after 100 ticks via 0x9124(0x176A0,0,100,0); return gp[378].
 *   0x17BBE(): return gp[378].   (plain getter)
 *   0x17BC4(flag):
 *       if (flag == 0)  tail-call 0x9124(0x178F8, 0, 1500, 0);   // schedule 0x178F8 after 1500 ticks
 *       else { 0x90B0(&0x178F8); tail-call 0x1798A(1, 0); }       // arm 0x178F8, then kick 0x1798A
 */
#include <stdint.h>

typedef struct {
    void (*c9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3);  /* 0x9124 scheduler */
    void (*c90b0)(void *cb);                                            /* 0x90B0 (arm) */
    void (*c1798a)(uint32_t a0, uint32_t a1);                           /* 0x1798A (tail) */
    void *cb_176a0;                                                     /* &0x176A0 */
    void *cb_178f8;                                                     /* &0x178F8 */
    uint8_t *gp377;                                                     /* &gp[377] */
    uint8_t gp378;                                                      /* gp[378] */
} rs_env_t;

/* 0x17B98 */
uint8_t retry_schedule_17b98(const rs_env_t *e) {
    *e->gp377 = 0;
    e->c9124(e->cb_176a0, 0, 100, 0);
    return e->gp378;
}

/* 0x17BBE */
uint8_t retry_get_17bbe(const rs_env_t *e) {
    return e->gp378;
}

/* 0x17BC4 */
void retry_branch_17bc4(const rs_env_t *e, uint32_t flag) {
    if (flag == 0) {
        e->c9124(e->cb_178f8, 0, 1500, 0);   /* tail: schedule later */
    } else {
        e->c90b0(e->cb_178f8);               /* arm now */
        e->c1798a(1, 0);                     /* tail kick */
    }
}
