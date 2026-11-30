/* Readable C for original v4.1.60 0x090B0..0x09122 (image base 0x8000): cancel a scheduled timer/callback. It searches
 * a 15-entry timer table (at RAM 0x2000BE08, 12-byte stride) for the entry whose callback field (+4) equals `cb`. If
 * found, it frees the entry's context (+8) via provider +104 (when non-null), clears the entry, and notifies the
 * scheduler through provider +92 with the slot's bit mask; if not found it returns 1. Offline structural description
 * only.
 *   NOTE: this is the CANCEL primitive that the callers pair with the scheduler 0x9124; several earlier reconstructions
 *   labelled 0x90B0 loosely as "arm" — functionally it removes a pending callback by identity. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    uint32_t pad0;
    void   (*cb)(void);   /* +4  callback */
    void    *ctx;         /* +8  context */
} timer_entry_t;

#define TIMER_TABLE ((volatile timer_entry_t *)0x2000BE08u)

typedef struct {
    void (*free_104)(void *ctx);                      /* provider +104 */
    void (*notify_92)(uint32_t a0, uint32_t mask);    /* provider +92 (tail) */
    uint8_t gp166;
} tc_env_t;

uint32_t timer_cancel_090b0(const tc_env_t *e, void (*cb)(void)) {
    for (int i = 0; i < 15; i++) {
        if (TIMER_TABLE[i].cb != cb)
            continue;

        void *ctx = TIMER_TABLE[i].ctx;
        if (ctx != 0)
            e->free_104(ctx);

        TIMER_TABLE[i].cb = 0;
        TIMER_TABLE[i].ctx = 0;
        e->notify_92(e->gp166, (uint16_t)(1u << i));   /* tail */
        return 0;   /* (tail; value unused) */
    }
    return 1;   /* not found */
}
