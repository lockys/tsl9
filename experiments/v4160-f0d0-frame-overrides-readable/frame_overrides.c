/* Readable C for original v4.1.60 0xF0D0..0xF414 (image base 0x8000): two frame observers and the function that
 * applies the pending field requests held in the 24-byte block at RAM 0x2000BF90 to an outgoing 12-byte frame.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0);       /* jal/tail to `addr`, returns a0 */
    void     (*event)(uint32_t code);                   /* 0x167A6 */
    void     (*frame_send)(const uint8_t *frame);       /* 0x12A08 */
} fo_env_t;

typedef struct {            /* RAM 0x2000BF90 */
    uint8_t req_6_345;      /* +0  one-shot: frame[6] bits 3..5 = 1 */
    uint8_t req_5_123;      /* +1  one-shot value: frame[5] bits 1..3 (value 2 also calls 0xDE82(1000)) */
    uint8_t req_6_01;       /* +2  one-shot value: frame[6] bits 0..1 */
    uint8_t seen_9_5;       /* +3  last observed frame[9] bit 5 */
    uint8_t want_9_5;       /* +4  wanted frame[9] bit 5 */
    uint8_t seen_3_0;       /* +5  last observed frame[3] bit 0 */
    uint8_t strip;          /* +6  when set: clear frame[5] bit0, frame[3] bit2, frame[10] bit7 */
    uint8_t hold3_a;        /* +7  force frame[3] bit 3 */
    uint8_t req_10_34;      /* +8  frame[10] bits 3..4 = 1 */
    uint8_t req_6_7;        /* +9  one-shot: frame[6] bit 7 */
    uint8_t req_3_5;        /* +10 one-shot: frame[3] bit 5 */
    uint8_t hold3_b;        /* +11 force frame[3] bit 3 (lowest priority) */
    uint8_t hold5_b;        /* +12 force frame[5] bit 7 (lowest priority) */
    uint8_t set3_a;         /* +13 frame[3] bit 3 = val3_a (highest priority) */
    uint8_t val3_a;         /* +14 */
    uint8_t set5_a;         /* +15 frame[5] bit 7 = val5_a (highest priority) */
    uint8_t val5_a;         /* +16 */
    uint8_t blink_a_phase;  /* +17 toggled by 0xF4D0 */
    uint8_t set3_b;         /* +18 frame[3] bit 3 = val3_b */
    uint8_t val3_b;         /* +19 */
    uint8_t set5_b;         /* +20 frame[5] bit 7 = val5_b */
    uint8_t val5_b;         /* +21 */
    uint8_t blink_b_step;   /* +22 counter of 0xF578 */
    uint8_t group_on;       /* +23 result of the 0xF0D0 classification */
} fo_state_t;

static uint8_t put_bit(uint8_t byte, unsigned bit, uint32_t on) {
    return (uint8_t)((byte & ~(1u << bit)) | ((on & 1u) << bit));
}

/* 0xF0D0: classify the high nibble of frame[4]. Values 1,3,4,6,7,9,11,13,14 count as "on", 2,5,8,10,12,15 as "off",
 * 0 is ignored. A change is reported with event 93 (on) / 92 (off). */
void observe_nibble(const fo_env_t *e, fo_state_t *s, const uint8_t *frame) {
    uint32_t hi = frame[4] >> 4;
    uint8_t on;
    if (hi == 0) return;
    on = hi != 15 && ((1u << hi) & 0x6ADAu) != 0;
    if (s->group_on == on) return;
    s->group_on = on;
    if (on) {
        e->call(0xB254, 0);
        e->call(0xDE82, 100);
        e->event(93);
    } else {
        if (hi != 10 && hi != 15) e->call(0xB520, 0);
        e->event(92);
    }
}

/* 0xF14A: track frame[3] bit 0 (events 82 on / 83 off) and frame[9] bit 5. */
void observe_bits(const fo_env_t *e, fo_state_t *s, const uint8_t *frame) {
    uint8_t b = frame[3] & 1u;
    uint8_t c = (frame[9] >> 5) & 1u;
    if (s->seen_3_0 != b) {
        s->seen_3_0 = b;
        if (!b) e->call(0xE20C, 0);                     /* reset_all_later */
        e->call(0x17BC4, b != 0);
        e->event(b ? 82u : 83u);
    }
    if (s->seen_9_5 != c) {
        s->seen_9_5 = c;
        s->want_9_5 = c;                                /* an observed change also becomes the wanted value */
    }
}

/* 0xF1C2: apply the pending requests to `frame`; send it when anything was applied or `force` is set. */
void apply_overrides(const fo_env_t *e, fo_state_t *s, uint8_t *frame, uint32_t force, uint8_t cfg0) {
    int changed = 1;

    /* frame[3] bit 3, by priority */
    if (s->set3_a)       frame[3] = put_bit(frame[3], 3, s->val3_a);
    else if (s->hold3_a) frame[3] |= 0x08;
    else if (s->set3_b)  frame[3] = put_bit(frame[3], 3, s->val3_b);
    else if (s->hold3_b) frame[3] |= 0x08;
    else changed = 0;

    /* frame[5] bit 7, by priority */
    if (s->set5_a)                                         { frame[5] = put_bit(frame[5], 7, s->val5_a); changed = 1; }
    else if ((cfg0 & 0x08) && e->call(0xD052, 0) == 2u)    { frame[5] |= 0x80; changed = 1; }
    else if (s->set5_b)                                    { frame[5] = put_bit(frame[5], 7, s->val5_b); changed = 1; }
    else if (s->hold5_b)                                   { frame[5] |= 0x80; changed = 1; }

    if (s->req_10_34) { frame[10] = (uint8_t)((frame[10] & ~0x18u) | 0x08u); changed = 1; }
    if (s->req_3_5)   { s->req_3_5 = 0; frame[3] |= 0x20; changed = 1; }
    if (s->req_6_7)   { s->req_6_7 = 0; frame[6] |= 0x80; changed = 1; }
    if (s->req_6_01)  { frame[6] = (uint8_t)((frame[6] & ~3u) | (s->req_6_01 & 3u)); s->req_6_01 = 0; changed = 1; }
    if (s->req_6_345) { s->req_6_345 = 0; frame[6] = (uint8_t)((frame[6] & ~0x38u) | 0x08u); changed = 1; }

    if (s->want_9_5 != s->seen_9_5 && e->call(0xD052, 0) == 2u) {
        frame[9] = put_bit(frame[9], 5, s->want_9_5);
        changed = 1;
    }
    if (s->req_5_123) {
        if (s->req_5_123 == 2) e->call(0xDE82, 1000);
        frame[5] = (uint8_t)((frame[5] & ~0x0Eu) | ((s->req_5_123 & 7u) << 1));
        s->req_5_123 = 0;
        changed = 1;
    }
    if (s->strip && ((frame[5] & 1u) || (frame[3] & 4u) || (frame[10] & 0x80u))) {
        frame[5] &= (uint8_t)~1u;
        frame[3] &= (uint8_t)~4u;
        frame[10] &= 0x7Fu;
        changed = 1;
    }
    if (changed || force) e->frame_send(frame);         /* tail call */
}
