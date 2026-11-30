/* Readable C for original v4.1.60 0x181A0..0x181C2 (image base 0x8000): a self-rescheduling retry callback.
 * It polls 0xB664(); if that returns nonzero (the awaited condition is satisfied) it stops. Otherwise it re-arms
 * itself by calling 0x90B0(&0x181A0) and tail-calls 0x18110(). The self pointer is PC-relative (auipc 0x181AA - 10).
 * This is the callback that 0x181D0 schedules via 0x9124(0x181A0, ...). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*cb664)(void);     /* 0xB664 */
    void (*c90b0)(void *cb);     /* 0x90B0 (re-arm) */
    void (*c18110)(void);        /* 0x18110 (tail) */
    void *self_181a0;            /* &0x181A0 */
} rc_env_t;

void retry_callback_181a0(const rc_env_t *e) {
    if (e->cb664() != 0)
        return;                   /* condition satisfied: stop retrying */

    e->c90b0(e->self_181a0);      /* re-arm this callback */
    e->c18110();                  /* tail call */
}
