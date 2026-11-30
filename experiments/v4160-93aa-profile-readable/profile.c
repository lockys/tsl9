/* Readable C for original v4.1.60 0x93AA..0x954E (image base 0x8000): a small periodic-sequence profile builder.
 * Block S @0x2000BEBC: u32 @+0 (cleared on start), u8 @+4 enabled, u8 @+5, u8 @+6, u16 @+8 value, u32 @+12 context,
 * u32 @+16 buffer of 6-byte entries (three u16: a, b, c). The 16-bit timer-block registers are at 0x40000400.. . */
#include <stdint.h>

typedef struct {
    uint32_t zero0;      /* +0  */
    uint8_t  enabled;    /* +4  */
    uint8_t  b5, b6;     /* +5, +6 */
    uint16_t pad7;
    uint16_t value;      /* +8  */
    uint16_t pad10;
    uint32_t ctx;        /* +12 */
    uint16_t *buf;       /* +16 (provider allocation, entries of 3 x u16) */
} profile_t;

typedef struct { volatile uint16_t r400, r424, r42c, r43c; } hw_t;  /* regs @0x40000400 / 424 / 42C / 43C */

typedef struct {
    void     (*free_buf)(void *p);              /* *(0x40068) */
    uint16_t *(*alloc)(uint32_t bytes);         /* *(0x40070) tail call */
} prof_env_t;

/* 0x93AA: start when either cfg[2] or the enabled flag is non-zero. */
void profile_hw_start(profile_t *s, hw_t *hw, uint8_t cfg2) {
    if ((cfg2 | s->enabled) == 0) return;
    s->b6 = 0; s->b5 = 0; s->zero0 = 0;
    hw->r424 = 0;
    hw->r400 |= 1u;
}

/* 0x93EE */
void profile_hw_stop(hw_t *hw) {
    hw->r42c = 0xFFFFu;
    hw->r43c = 0;
    hw->r400 = (uint16_t)(hw->r400 & 0xFFFEu);
}

/* 0x9410: release the previous buffer (stopping the hardware) and allocate n 6-byte entries. */
uint16_t *profile_alloc(const prof_env_t *e, profile_t *s, hw_t *hw, uint32_t n) {
    if (s->buf) {
        e->free_buf(s->buf);
        s->buf = 0;
        s->ctx = 0;
        profile_hw_stop(hw);
    }
    return e->alloc(n * 6u);
}

/* 0x9454: idx 0..19 -> idx+1 entries of {3000, 40, 80} and entry[idx].a = 0; idx > 19 -> 2 entries {3000, idx, 0, 0};
 * then (re)start the hardware. */
void profile_set(const prof_env_t *e, profile_t *s, hw_t *hw, uint8_t cfg2, uint32_t idx) {
    if (idx > 19u) {
        s->buf = profile_alloc(e, s, hw, 2);
        if (!s->buf) return;
        s->buf[0] = 3000; s->buf[1] = (uint16_t)idx; s->buf[2] = 0; s->buf[3] = 0;
    } else {
        uint32_t last = idx & 0xFFu;
        s->buf = profile_alloc(e, s, hw, (last + 1u) & 0xFFu);
        if (!s->buf) return;
        for (uint32_t i = 0; i != last; i = (i + 1u) & 0xFFu) {
            s->buf[i * 3] = 3000; s->buf[i * 3 + 1] = 40; s->buf[i * 3 + 2] = 80;
        }
        s->buf[idx * 3] = 0;
    }
    profile_hw_start(s, hw, cfg2);
}

/* 0x94EE: enable, store value/context, then tail-call cb(0). */
void profile_enable(profile_t *s, void (*cb)(uint32_t), uint32_t ctx, uint16_t value) {
    s->enabled = 1; s->value = value; s->ctx = ctx;
    cb(0);
}

/* 0x9508: fixed 3-entry profile {435,80,80, 435,130,0, 0,...} then start. */
void profile_fixed3(const prof_env_t *e, profile_t *s, hw_t *hw, uint8_t cfg2) {
    s->buf = profile_alloc(e, s, hw, 3);
    if (!s->buf) return;
    s->buf[0] = 435; s->buf[3] = 435;
    s->buf[1] = 80;  s->buf[2] = 80;
    s->buf[4] = 130; s->buf[5] = 0; s->buf[6] = 0;
    profile_hw_start(s, hw, cfg2);
}
