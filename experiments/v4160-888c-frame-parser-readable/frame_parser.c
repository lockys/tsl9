/* Readable C for original v4.1.60 0x888C..0x8A56 (image base 0x8000): a byte-stream frame parser.
 * Wire format (as implemented): 0x55, 0x7F, cmd, len_hi, len_lo, payload[len], checksum
 * where checksum = (cmd + len_hi + len_lo + sum(payload)) & 0xFF; payload length 1..1040.
 * On a valid frame it calls 0x14056(ctx, cmd, payload, len); state resets after every frame/error.
 * All state lives at GP-relative RAM; here it is an explicit struct. */
#include <stdint.h>

typedef struct {
    uint8_t  state;        /* GP+156: 0 idle, 1 got 0x55, 2 got 0x7F, 3 got cmd, 4 got len_hi, 5 payload, 6 checksum */
    uint8_t  cmd;          /* GP+164 */
    uint8_t  sum;          /* GP+165 */
    uint16_t index;        /* GP+138 payload bytes stored */
    uint16_t length;       /* GP+142 */
    uint32_t last_tick;    /* GP+160 */
    uint8_t  payload[1040];/* 0x2000B9D8: buffer; index is range-checked against 1039 (see note) */
} parser_t;

typedef uint32_t (*tick_fn)(void);                                                   /* 0x81B0 */
typedef void (*deliver_fn)(uint32_t ctx, uint32_t cmd, const uint8_t *payload, uint32_t len); /* 0x14056 */

static void reset(parser_t *p) { p->state = 0; }

/* Feed one byte; mirrors the states at 0x8938..0x8A50. */
static void feed(parser_t *p, uint8_t c, uint32_t ctx, deliver_fn deliver) {
    switch (p->state) {
    case 0:  if (c == 0x55) p->state = 1; return;
    case 1:  if (c == 0x7F) { p->state = 2; p->sum = 0; } else reset(p); return;
    case 2:  p->state = 3; p->cmd = c; p->sum = (uint8_t)(c + p->sum); return;
    case 3:  p->state = 4; p->length = (uint16_t)(c << 8); p->sum = (uint8_t)(c + p->sum); return;
    case 4:
        p->index = 0;
        p->length = (uint16_t)(p->length | c);
        p->state = p->length == 0 ? 6 : (p->length > 1040 ? 0 : 5);
        p->sum = (uint8_t)(c + p->sum);
        return;
    case 5:
        if (p->index > 1039) { reset(p); return; }
        p->payload[p->index++] = c;
        p->state = (p->index < p->length) ? 5 : 6;
        p->sum = (uint8_t)(c + p->sum);
        return;
    case 6:
        if (p->sum == c) deliver(ctx, p->cmd, p->payload, p->length);
        reset(p); return;
    default: reset(p); return;
    }
}

/* Entry 0x888C. f = descriptor: f[0] type (must be 2), f[8] bit5 = busy, f[4] -> u16 id, u16 at f+10.
 * Returns 8 (busy), 0 otherwise; id 0x2902 is forwarded to the provider at *(0x40144) with a5 = 1. */
#define DESC_BUSY 0x20u
uint32_t frame_parser(parser_t *p, uint32_t ctx, const uint8_t *data, uint32_t len,
                      uint8_t desc_type, uint8_t desc_flags, uint16_t desc_id, uint16_t desc_val,
                      uint16_t expect_id, uint16_t expect_val, int *forwarded,
                      tick_fn tick, deliver_fn deliver) {
    *forwarded = 0;
    if (desc_flags & DESC_BUSY) return 8;
    if (desc_type != 2) return 0;
    if (desc_id == 0x2902) { *forwarded = 1; return 0; }
    if (desc_id != expect_id) return 0;
    if (desc_val != expect_val) return 0;
    uint32_t now = tick();
    if (now - p->last_tick > 299u) p->state = 0;      /* inter-byte timeout: drop partial frame */
    p->last_tick = now;
    for (uint32_t i = 0; (uint16_t)i < len; i++) feed(p, data[i], ctx, deliver);
    return 0;
}
