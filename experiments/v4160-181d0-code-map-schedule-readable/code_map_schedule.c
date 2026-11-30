/* Readable C for original v4.1.60 0x181D0..0x18212 (image base 0x8000): map a signed code to a value, arm a timer,
 * and hand off. It classifies the signed argument `code` into a small value, schedules callback 0x181A0 after 50 ticks
 * via 0x9124(0x181A0, 1, 50, 0), then tail-calls 0x1802E(value, 200, 1) and returns its result.
 *   code == 1   -> 1
 *   code == -1  -> 2
 *   code > 1    -> 32   (signed comparison)
 *   otherwise   -> 16   (code == 0 or code <= -2)
 * The callback pointer 0x181A0 is PC-relative (auipc 0x181F8 - 88). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*c9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3);  /* 0x9124 scheduler */
    uint32_t (*c1802e)(uint32_t value, uint32_t a1, uint32_t a2);       /* 0x1802E (tail) */
    void *cb_181a0;                                                     /* &0x181A0 */
} cms_env_t;

uint32_t code_map_schedule_181d0(const cms_env_t *e, int32_t code) {
    uint32_t value;
    if (code == 1)
        value = 1;
    else if (code == -1)
        value = 2;
    else if (code > 1)
        value = 32;
    else
        value = 16;

    e->c9124(e->cb_181a0, 1, 50, 0);
    return e->c1802e(value, 200, 1);
}
