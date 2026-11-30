/* Readable C for original v4.1.60 0x13DD4..0x13E0C (image base 0x8000): a periodic tick handler. Registers itself
 * (its own address 0x13DD4) via 0x90B0, runs the throttled status refresh (0x13D48), then checks a condition (0x81AA):
 * if it is nonzero the handler returns; otherwise it schedules a follow-up callback (0x13F88) after 300 ticks via
 * 0x9124. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*register_self)(void (*self)(void));                                  /* 0x90B0 */
    void (*refresh)(void);                                                      /* 0x13D48 */
    uint32_t (*done)(void);                                                     /* 0x81AA */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);  /* 0x9124 (tail) */
    void (*followup)(void);                                                     /* 0x13F88 */
    void (*self)(void);                                                         /* 0x13DD4 */
} th_env_t;

void tick_handler(const th_env_t *e) {
    e->register_self(e->self);
    e->refresh();
    if (e->done() != 0)
        return;
    e->schedule(e->followup, 0, 300, 0);
}
