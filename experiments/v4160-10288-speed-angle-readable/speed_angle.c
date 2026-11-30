/* Readable C for original v4.1.60 0x10288..0x1056E (image base 0x8000): two frame decoders that turn a 9-bit
 * unsigned value (GP+80, compared against the bands 5..10, 15..20, ... so presumably a speed) and a 14-bit value
 * with offset 0x2000 (GP+320, presumably an angle) into threshold events. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0);       /* jal/tail to `addr`, returns a0 */
    void     (*event)(uint32_t code);                   /* 0x167A6 */
    void     (*changed)(void);                          /* 0x13C4E */
    /* 0x8248 gate: value inside [lo, hi] and *flag == 0 -> *flag = 1, event when 0xD052() == 4; outside -> *flag = 0 */
    void     (*band_gate)(uint32_t value, uint32_t lo, uint32_t hi, uint8_t *flag, uint32_t code);
} sa_env_t;

typedef struct {
    uint16_t value;         /* GP+80  */
    uint8_t  bit;           /* GP+82: frame[7] bit 1 */
    uint8_t  over_limit;    /* GP+308 */
    uint8_t  moving;        /* GP+309 */
    uint8_t  band[7];       /* GP+310, 312..316 are the six band flags; band[1] (GP+311) is the "> 137" latch */
    uint8_t  angle_stage;   /* GP+317: 0 centred, 1..3 = passed 200 / 450 / 900 */
    int16_t  angle;         /* GP+320 */
} sa_state_t;

/* 0x10288 */
void speed_update(const sa_env_t *e, sa_state_t *s, const uint8_t *frame, uint8_t cfg7) {
    uint32_t v = ((uint32_t)(frame[7] & 1u) << 8) | frame[6];
    uint8_t bit = (frame[7] >> 1) & 1u;
    if (v == 511) v = 0;                                /* "not available" */

    if (s->value != v) {
        int stopped;
        s->value = (uint16_t)v;
        if (cfg7 & 4) {
            if (v > 137) {
                if (!s->band[1]) {
                    s->band[1] = 1;
                    if (e->call(0x8202, 0)) { e->call(0xAC0A, 0); e->call(0xB0B0, 4); }
                }
            } else {
                s->band[1] = 0;
            }
        }
        stopped = (v == 0);
        if (stopped) {
            s->moving = 0;
            e->event(138);
        } else if (!s->moving) {
            s->moving = 1;
            if (e->call(0xD052, 0) == 4u) e->event(149);
        }
        e->band_gate(v,  5, 10, &s->band[0], 139);
        e->band_gate(v, 15, 20, &s->band[2], 140);
        e->band_gate(v, 25, 30, &s->band[3], 141);
        e->band_gate(v, 35, 40, &s->band[4], 142);
        e->band_gate(v, 45, 50, &s->band[5], 143);
        e->band_gate(v, 55, 60, &s->band[6], 144);
        e->changed();
        {
            uint8_t limit = (uint8_t)(e->call(0xAB68, 0) * 5u + 10u);
            if (!s->over_limit) {
                if (v > limit && limit > 59) { s->over_limit = 1; e->event(159); }
            } else if (v <= limit) {
                s->over_limit = 0;
                e->event(158);
            }
        }
    }
    if (s->bit != bit) { s->bit = bit; e->changed(); }  /* tail call */
}

uint16_t speed_get(const sa_state_t *s)     { return s->value; }    /* 0x10402 */
uint8_t  speed_bit_get(const sa_state_t *s) { return s->bit; }      /* 0x10408 */

/* 0x1040E: event only while 0x828C() is true, 0xD052() == 4 and 0x8202() is false. */
void event_if_ready(const sa_env_t *e, uint32_t code) {
    if (!e->call(0x828C, 0)) return;
    if (e->call(0xD052, 0) != 4u) return;
    if (e->call(0x8202, 0)) return;
    e->event(code);
}

/* 0x10440: negative side reports 171/172/173, positive side 174/175/176, back to centre (|angle| <= 60) reports 170. */
void angle_update(const sa_env_t *e, sa_state_t *s, const uint8_t *frame, uint8_t cfg7) {
    int32_t a;
    s->angle = (int16_t)((((uint32_t)(frame[6] & 0x3Fu) << 8) | frame[5]) - 0x2000u);
    a = s->angle;

    if ((cfg7 & 0x80) && s->value <= 30 && (a < -249 || a > 249)) e->call(0xF414, 0);    /* hold3_start */

    if (a >= -60 && a <= 60) {
        if (!s->angle_stage) return;
        s->angle_stage = 0;
        event_if_ready(e, 170);
    } else if (s->angle_stage == 0) {
        if (a < -200)      { s->angle_stage = 1; event_if_ready(e, 171); }
        else if (a > 200)  { s->angle_stage = 1; event_if_ready(e, 174); }
        else return;
    } else if (s->angle_stage == 1) {
        if (a < -450)      { s->angle_stage = 2; event_if_ready(e, 172); }
        else if (a > 450)  { s->angle_stage = 2; event_if_ready(e, 175); }
        else return;
    }
    /* 0x104B8: a stage-2 state may advance to stage 3 in the same call */
    if (s->angle_stage == 2) {
        if (a < -900)      { s->angle_stage = 3; event_if_ready(e, 173); }
        else if (a > 900)  { s->angle_stage = 3; event_if_ready(e, 176); }
    }
}

/* 0x10556 */
uint16_t angle_abs(const sa_state_t *s) { return (uint16_t)(s->angle < 0 ? -s->angle : s->angle); }
