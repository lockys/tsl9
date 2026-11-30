/* Readable C for original v4.1.60 0xEBAC..0xEE30 (image base 0x8000): the press tracker that feeds
 * input_dispatch (0xE220), a "store and report change" helper, a frame checksum and three small flag handlers.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0, uint32_t a1, uint32_t a2);   /* jal/tail to `addr`, returns a0 */
    uint32_t (*now)(void);                                                    /* 0x81B0 */
    void     (*dispatch)(uint32_t id, uint32_t count, uint32_t phase);        /* 0xE220 */
    void     (*event)(uint32_t code);                                         /* 0x167A6 */
    void     (*frame_get)(uint32_t a0, uint32_t a1, uint8_t *frame);          /* 0x82A8 */
    void     (*frame_send)(const uint8_t *frame);                             /* 0x12A08 */
} pt_env_t;

typedef struct {
    uint8_t  state;     /* +0: 0 idle, 1 held (short), 2 held (long reported) */
    uint8_t  count;     /* +1: consecutive activations of the same id; 255 = sequence invalid */
    uint8_t  id;        /* +2 */
    uint8_t  pad;
    uint32_t since;     /* +4: time of the last activation */
} pt_state_t;

enum { PT_GAP_TICKS = 499 };

/* 0xEBAC: `cur` is the currently active id, `none` the value that means "nothing active". */
void press_track(const pt_env_t *e, uint32_t cur, uint32_t none, pt_state_t *s) {
    switch (s->state) {
    case 0:
        if (cur == none) {
            if (!s->count) return;
            if (e->now() - s->since <= PT_GAP_TICKS) return;
            if (s->count != 255) e->dispatch(s->id, s->count, 2);     /* sequence finished: report count */
            s->count = 0;
            return;
        }
        if ((uint8_t)(cur - 58u) <= 3u || (s->count != 255 && (s->count == 0 || s->id == cur))) {
            uint8_t n = (uint8_t)(s->count + 1u);
            s->id = (uint8_t)cur;
            s->count = n;
            s->state = 1;
            e->dispatch(cur, n, 0);                                   /* activation */
        } else {
            s->count = 255;                                           /* a different id interrupts the sequence */
        }
        s->since = e->now();
        return;
    case 1:
        if (s->id != cur) {
            s->state = 0;
            e->dispatch(s->id, s->count, 1);                          /* released before the long threshold */
            return;
        }
        if (e->now() - s->since <= PT_GAP_TICKS) return;
        s->state = 2;
        e->dispatch(s->id, s->count, 3);                              /* long hold */
        return;
    case 2:
        if (cur != none) return;
        e->dispatch(s->id, s->count, 4);                              /* released after a long hold */
        s->state = 0;
        s->count = 0;
        return;
    default:
        return;
    }
}

/* 0xECA8: accept `v` only when it is `va` or `vb`; store it. When 0x828C() is true and the stored value changed,
 * report `code_a` (v == va) or `code_b` and return the 0x828C() result; otherwise return 0. */
uint32_t store_and_report(const pt_env_t *e, uint8_t *slot, uint32_t v, uint32_t code_a, uint32_t code_b,
                          uint32_t va, uint32_t vb) {
    uint32_t live;
    if (v != va && v != vb) return 0;
    live = e->call(0x828C, 0, 0, 0);
    if (!live) { *slot = (uint8_t)v; return 0; }
    if (*slot == v) return 0;
    *slot = (uint8_t)v;
    e->event(v == va ? code_a : code_b);
    return live;
}

/* 0xED00: 8-bit sum of frame[0], frame[1] and the frame[2] payload bytes starting at frame[3], leaving out
 * payload index `skip`. */
uint8_t frame_sum_skip(const uint8_t *frame, uint32_t skip) {
    uint8_t sum = (uint8_t)(frame[0] + frame[1]);
    for (uint32_t i = 0; i < frame[2]; i++)
        if (i != skip) sum = (uint8_t)(sum + frame[3 + i]);
    return sum;
}

/* frame type (1, 9): bit2 of byte 3 carries the flag */
static void frame_set_bit2(uint8_t *frame, uint32_t on) {
    frame[3] = (uint8_t)((frame[3] & ~4u) | ((on & 1u) << 2));
}

/* 0xED36: `shadow` = GP+264, cfg8 = cfg[8]. Only the transitions 0 -> 1 and 1 -> 0 produce an action. */
void flag264_set(const pt_env_t *e, uint8_t *shadow, uint8_t cfg8, uint32_t v) {
    uint8_t frame[12];
    if (!(cfg8 & 0x40) || *shadow == v) return;
    if ((*shadow == 1 && v == 0) || (*shadow == 0 && v == 1)) {
        e->call(0xBD5A, v != 0, 0, 0);
        e->frame_get(1, 9, frame);
        frame_set_bit2(frame, v);
        if (frame[2]) e->frame_send(frame);
    }
    *shadow = (uint8_t)v;
}

/* 0xEDA6: `last` = GP+266, `owned` = GP+265 (set when this handler switched 0xCC78 on itself). */
void flag266_set(const pt_env_t *e, uint8_t *last, uint8_t *owned, uint8_t cfg8, uint32_t v) {
    if (*last == v) return;
    *last = (uint8_t)v;
    if (!(cfg8 & 0x20)) return;
    if (v) {
        *owned = (uint8_t)(e->call(0xCC82, 0, 0, 0) ^ 1u);
        if (*owned) e->call(0xCC78, 1, 0, 0);
    } else if (*owned) {
        e->call(0xCC78, 0, 0, 0);
    }
}

/* 0xEDF2: toggle the byte at RAM 0x2000BF8C and send it in bit2 of frame (1, 9). */
void flag_bf8c_toggle(const pt_env_t *e, uint8_t *flag) {
    uint8_t frame[12];
    e->frame_get(1, 9, frame);
    *flag ^= 1u;
    frame_set_bit2(frame, *flag);
    e->frame_send(frame);
}
