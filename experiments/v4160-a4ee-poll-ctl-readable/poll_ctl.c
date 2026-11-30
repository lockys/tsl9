/* Readable C for original v4.1.60 0xA4EE..0xA6D8 (image base 0x8000): controller around the 0xA3CC poll (see select.c).
 * Offline structural description only. S block @0x2000BED0: +0 latch, +1 state (0 idle, 1 stopped, 2 armed, 3 running),
 * +3 code_in; GP+353 flag, GP+357 kind; cfg = *(GP+84): cfg[4], cfg[6]. */
#include <stdint.h>

typedef struct {
    uint32_t (*enabled)(void);                                  /* 0x8202 */
    uint32_t (*gate)(void);                                     /* 0x8440 */
    uint32_t (*ready)(void);                                    /* 0xA38E (runs select.c sel_ready) */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 (tail) */
    void     (*timer_cancel)(uint32_t cb);                      /* 0x90B0 */
    void     (*notify)(uint32_t v);                             /* 0x13D48 tail */
} pc_env_t;

typedef struct { uint8_t latch, state, pad2, code_in; uint8_t flag353, kind, cfg4, cfg6; } pc_t;

enum { CB_POLL = 0xA3CC, CB_FROM = 0xA4CC, CB_LATCH = 0xA4D8 };

/* 0xA4EE: x = event code (1 or 2 = start/stop request, otherwise a timeout-style event). */
void pc_event(const pc_env_t *e, pc_t *s, uint32_t x) {
    if ((uint8_t)(x - 1u) > 1u) {                                   /* 0xA602 */
        if (s->state != 2) return;
        if (!e->ready()) { s->state = 1; return; }
        s->state = 3; s->pad2 = 0;
        e->timer_start(CB_POLL, 0, ((s->cfg6 >> 1) & 7u) * 1000u + 100u, 0);
        return;
    }
    if (!e->enabled()) {                                            /* 0xA5D6 */
        if (s->state != 3) return;
        s->state = 2;
        e->timer_cancel(CB_POLL);
        return;
    }
    uint32_t c4 = s->cfg4;
    if (s->latch) {
        s->latch = 0;
        uint32_t m6 = c4 & 6u, m32 = c4 & 32u;
        if (m32) { if (m6) return; if (!s->flag353) return; }
        else {
            if (!m6) return;
            if (!s->state) return;
            if (s->flag353) return;
            s->state = 2;
            e->timer_cancel(CB_POLL);
        }
        if ((uint8_t)(s->kind - 1u) > 3u) return;
        s->code_in = (uint8_t)x;
        e->timer_start(CB_FROM, 0, 500, 0);
        return;
    }
    if ((c4 & 38u) != 32u) return;
    if (!s->flag353) return;
    if (!e->gate()) return;
    s->code_in = (uint8_t)x;
    e->timer_start(CB_LATCH, 0, 500, 0);
}

/* 0xA658 */
void pc_set_latch(pc_t *s) { s->latch = 1; }

/* 0xA664 */
void pc_stop(const pc_env_t *e, pc_t *s) {
    if (!(s->cfg4 & 6u)) return;
    if ((s->cfg4 & 32u) | s->state) return;
    s->state = 1;
    e->timer_cancel(CB_POLL);
    e->notify(0);
}

/* 0xA6AA */
void pc_resume(const pc_env_t *e, pc_t *s) {
    if (!s->state) return;
    s->state = 0;
    e->timer_cancel(CB_POLL);
    e->notify(0);
}
