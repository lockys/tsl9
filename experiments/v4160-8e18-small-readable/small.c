/* Readable C for original v4.1.60 0x8E18..0x8E6A and 0x8E6A..0x8E88 (image base 0x8000). */
#include <stdint.h>

typedef void (*handle_fn)(uint32_t handle);                                  /* *(0x4017C) */
typedef void (*state_fn)(uint32_t peer, uint32_t op, uint32_t arg);          /* *(0x40058) */

/* 8E18: for each of the two connection handles (u16 @GP+150, @GP+154) that is not 0xFFFE (free), call the provider. */
void conn_release_all(uint16_t h0, uint16_t h1, handle_fn release) {
    if (h0 != 0xFFFEu) release(h0);
    if (h1 != 0xFFFEu) release(h1);
}

/* 8E6A: store two parameter bytes at GP+145 / GP+146 (used by the advertising dispatcher at 0x8C82:
 * byte_145 goes into the advertising payload, slow_mode selects the 3200 vs 800 interval), then
 * tail-call the state provider (peer byte @GP+144, op 1, arg 2). */
typedef struct { uint8_t peer; uint8_t byte_145; uint8_t slow_mode; } adv_params_t;
void adv_set_params(adv_params_t *s, uint8_t b145, uint8_t slow, state_fn state) {
    s->byte_145 = b145;
    s->slow_mode = slow;
    state(s->peer, 1u, 2u);
}
