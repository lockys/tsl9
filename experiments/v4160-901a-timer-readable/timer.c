/* Readable C for original v4.1.60 0x901A..0x9250 (image base 0x8000): a software-timer table over the provider's
 * hardware timer. 15 entries of 12 bytes at 0x2000BE08: byte0 = repeat flag, u32@4 = callback (0 = free),
 * u32@8 = argument (a provider packet that is freed on replace/cancel). `timer_ch` (byte @GP+166) is the id the
 * provider returned when 0x907A registered 0x901A as the timer-expiry callback. */
#include <stdint.h>

#define NTIMERS 15u
typedef struct { uint8_t repeat; uint8_t pad[3]; uint32_t cb; uint32_t arg; } timer_t_;   /* 12 bytes */

typedef struct {
    void     (*fill)(void *dst, uint32_t v, uint32_t len);          /* *(0x40048) */
    uint32_t (*register_expiry)(uint32_t code_addr);                 /* *(0x40080) */
    void     (*free_arg)(uint32_t arg);                              /* *(0x40068) */
    uint32_t (*arm_now)(uint32_t ch, uint32_t mask);                 /* *(0x40050) tail: fire at once */
    uint32_t (*disarm)(uint32_t ch, uint32_t mask);                  /* *(0x4005C) tail */
    uint32_t (*arm_periodic)(uint32_t ch, uint32_t mask, uint32_t ticks); /* *(0x4022C) tail */
    uint32_t (*arm_oneshot)(uint32_t ch, uint32_t mask, uint32_t ticks);  /* *(0x40058) */
} timer_env_t;

/* 0x907A */
uint8_t timer_init(const timer_env_t *e, timer_t_ tbl[NTIMERS]) {
    e->fill(tbl, 0, 180);
    return (uint8_t)e->register_expiry(0x901A);
}

/* 0x901A: expiry callback for the fired-mask `mask`; run the first set entry's callback, return mask with that bit cleared.
 * Entries without a callback are just cleared; non-repeating entries are released before the call. */
typedef void (*cb_fn)(uint32_t arg);
uint32_t timer_expire(timer_t_ tbl[NTIMERS], uint32_t unused, uint32_t mask) {
    (void)unused;
    for (uint32_t i = 0; i < NTIMERS; i++) {
        if (!((int32_t)mask >> i & 1)) continue;
        timer_t_ *t = &tbl[i];
        if (t->cb) {
            cb_fn cb = (cb_fn)(uintptr_t)t->cb;
            uint32_t arg = t->arg;
            if (t->repeat == 0) { t->cb = 0; t->arg = 0; }
            cb(arg);
        }
        return ((1u << i) ^ mask) & 0xFFFFu;
    }
    return 0;
}

/* 0x90B0: cancel the timer with callback `cb`; 1 if none. */
uint32_t timer_cancel(const timer_env_t *e, timer_t_ tbl[NTIMERS], uint8_t ch, uint32_t cb) {
    for (uint32_t i = 0; i < NTIMERS; i++) {
        if (tbl[i].cb != cb) continue;
        if (tbl[i].arg) e->free_arg(tbl[i].arg);
        tbl[i].cb = 0; tbl[i].arg = 0;
        return e->disarm(ch, (uint16_t)(1u << i));
    }
    return 1;
}

/* 0x9124: start/replace the timer for `cb`. interval is in 1/1000 units; ticks = interval*1000/625.
 * interval == 0 and a free entry -> arm for immediate firing. Returns 1 if the table is full. */
uint32_t timer_start(const timer_env_t *e, timer_t_ tbl[NTIMERS], uint8_t ch,
                     uint32_t cb, uint8_t repeat, uint32_t interval, uint32_t arg) {
    uint32_t i;
    if (interval == 0) {
        for (i = 0; i < NTIMERS; i++) if (tbl[i].cb == 0) {
            tbl[i].cb = cb; tbl[i].repeat = 0; tbl[i].arg = arg;
            return e->arm_now(ch, (uint16_t)(1u << i));
        }
    }
    for (i = 0; i < NTIMERS; i++) if (tbl[i].cb == cb) {
        if (tbl[i].arg) e->free_arg(tbl[i].arg);
        goto arm;
    }
    for (i = 0; i < NTIMERS; i++) if (tbl[i].cb == 0) { tbl[i].cb = cb; goto arm; }
    return 1;
arm:
    tbl[i].repeat = repeat; tbl[i].arg = arg;
    {
        uint32_t ticks = interval * 1000u / 625u;
        uint16_t mask = (uint16_t)(1u << i);
        if (repeat) return e->arm_periodic(ch, mask, ticks);
        return e->arm_oneshot(ch, mask, ticks) == 0;
    }
}
