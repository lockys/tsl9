/* Readable C for original v4.1.60 0x107C0 / 0x107C6 / 0x10816 (image base 0x8000): the bounded-retry helper and two
 * small schedulers around the connection state machine. Offline structural description only.
 *   0x107C0()                        : 0x1074C(0).   // state-change to 0 (the handler 0x1070A arms)
 *   0x107C6(counter, limit, state, cb, cb_arg):
 *       r = cb(cb_arg);
 *       if (r == 0) { *counter = 0; return; }                  // callee reports done -> reset
 *       inc = (*counter + 1) & 0xFF;
 *       if (inc >= limit) { *counter = 0; 0x820C(0); 0x1074C(state); }   // retries exhausted -> give up (tail)
 *       else *counter = inc;                                   // keep retrying
 *   0x10816(secs)                    : [0x2000BFB8] = 1; schedule 0x1061C after max(secs,1)*1000 ticks. */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)

typedef struct {
    void (*state_change_1074c)(uint32_t state);   /* 0x1074C */
    void (*notify_820c)(uint32_t a0);             /* 0x820C */
    void (*schedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void *cb_1061c;                               /* &0x1061C */
} rc_env_t;

/* 0x107C0 */
void state_reset_107c0(const rc_env_t *e) {
    e->state_change_1074c(0);
}

/* 0x107C6 */
void bounded_retry_107c6(const rc_env_t *e, uint8_t *counter, uint32_t limit, uint32_t state,
                         uint32_t (*cb)(uint32_t), uint32_t cb_arg) {
    if (cb(cb_arg) == 0) {
        *counter = 0;            /* done */
        return;
    }
    uint8_t inc = (uint8_t)(*counter + 1);
    if (inc >= limit) {
        *counter = 0;            /* exhausted */
        e->notify_820c(0);
        e->state_change_1074c(state);   /* tail */
    } else {
        *counter = inc;          /* retry again later */
    }
}

/* 0x10816 */
void arm_rearm_timer_10816(const rc_env_t *e, uint32_t secs) {
    uint32_t t = (secs == 0) ? 1 : secs;
    *FLAG_BFB8 = 1;
    e->schedule_9124(e->cb_1061c, 0, t * 1000u, 0);
}
