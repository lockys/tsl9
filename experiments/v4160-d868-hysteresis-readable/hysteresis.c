/* Readable C for original v4.1.60 0xD868..0xD956 (image base 0x8000): a timed 3-state debounce and two kind-based mappers.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*now)(void);                                          /* 0x81B0 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
} hy_env_t;

/* 0xD868: x = hold time in seconds (0 disables), y = input. state: 0 idle, 1 timing, 2 fired. Returns y once, when the input
 * has been held for x*1000 ticks; otherwise 0. */
uint32_t debounce(const hy_env_t *e, uint32_t x, uint32_t y, uint8_t *state, uint32_t *t0) {
    if (!x) return 0;
    switch (*state) {
    case 0:
        if (y) { *t0 = e->now(); *state = 1; }
        return 0;
    case 1:
        if (!y) { *state = 0; return 0; }
        if (e->now() - *t0 < x * 1000u) return 0;
        *state = 2;
        return y;
    case 2:
        if (!y) *state = 0;
        return 0;
    default:
        return 0;
    }
}

/* 0xD8E2: kind 7/8 return 3 directly; others first arm a 250-tick timer for `cb`. */
uint32_t kind_arm(const hy_env_t *e, uint32_t kind, uint32_t cb) {
    if ((uint8_t)(kind - 7u) > 1u) e->timer_start(cb, 0, 250, 0);
    return 3;
}

/* 0xD90E: x -> class number (2,3,6) for kind 7/8; other kinds arm a timer for y and return 3. */
uint32_t kind_class(const hy_env_t *e, uint32_t kind, uint32_t x, uint32_t y) {
    if ((uint8_t)(kind - 7u) > 1u) { e->timer_start(y, 0, 250, 0); return 3; }
    if (x == 1u) return 6;
    if (x == 0u) return 3;
    return 2u + ((uint8_t)(x - 3u) > 1u);
}
