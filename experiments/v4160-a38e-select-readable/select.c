/* Readable C for original v4.1.60 0xA38E..0xA4EE (image base 0x8000): a periodic poll plus an output-code selector.
 * Offline structural description only. RAM bytes (0x2000BED0 block): +1 `done`, +2 `ticks`, +3 `code_in`, +4 `latched`;
 * GP+357 `kind` (small enum). All other callees are modelled as callbacks. */
#include <stdint.h>

typedef struct {
    uint32_t (*busy)(void);                                    /* 0xABF2 */
    uint32_t (*status)(void);                                  /* 0xAB5E */
    uint32_t (*metric_a)(void);                                /* 0x10402 */
    uint32_t (*metric_b)(void);                                /* 0x10556 */
    uint32_t (*enabled)(void);                                 /* 0x8202 */
    void     (*finish)(uint32_t v);                            /* 0xAC0A tail */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*timer_cancel)(uint32_t cb);                     /* 0x90B0 tail */
    void     (*out_basic)(uint32_t code);                      /* 0xB6F4 tail */
    void     (*out_pair)(uint32_t code, uint32_t arg);         /* 0xCD58 tail */
} sel_env_t;

typedef struct { uint8_t done, ticks, code_in, latched; uint8_t kind; } sel_t;

/* 0xA38E: 1/0 result from `kind-1` window, 0xABF2() and the enabled flag. */
uint32_t sel_ready(const sel_env_t *e, const sel_t *s) {
    uint32_t v = (uint8_t)(s->kind - 1u);
    uint32_t en = e->enabled();
    if (v > 1u) return en ? 0u : 1u;
    if (e->busy()) return en ? (en & 1u) : 1u;
    return en & 1u;
}

/* 0xA3CC: periodic poll (re-armed every 1000 until 30 ticks). */
void sel_poll(const sel_env_t *e, sel_t *s) {
    uint32_t cond = 0;
    if (e->metric_a() > 34u) cond = e->metric_b() < 61u;
    int go;
    if (e->busy()) go = (e->status() == 2u) ? (cond != 0) : 0;
    else go = (cond != 0);
    if (go) {
        s->done = 1;
        if (!sel_ready(e, s)) return;
        e->finish(1);
        return;
    }
    s->ticks = (uint8_t)(s->ticks + 1u);
    if (s->ticks > 29u) { s->ticks = 0; s->done = 1; e->timer_cancel(0xA3CCu); return; }
    e->timer_start(0xA3CCu, 0, 1000, 0);
}

/* 0xA476: choose an output code. `x` window 1..2, `y` direction. */
void sel_code(const sel_env_t *e, const sel_t *s, uint32_t x, uint32_t y) {
    if ((uint8_t)(x - 1u) > 1u) return;
    uint32_t k = s->kind;
    if (k <= 10u && ((1630u >> k) & 1u)) {
        uint32_t code = y ? (x == 2 ? 6u : 2u) : (x == 2 ? 4u : 8u);
        e->out_pair(code, 4);
        return;
    }
    uint32_t t = x - 2u;
    uint32_t c = y ? (t != 0) : (t == 0);
    e->out_basic(c + 6u);
}

/* 0xA4CC / 0xA4D8 */
void sel_from_code(const sel_env_t *e, const sel_t *s) { sel_code(e, s, s->code_in, 0); }
void sel_latch(const sel_env_t *e, sel_t *s) { s->latched = 1; sel_code(e, s, s->code_in, 1); }
