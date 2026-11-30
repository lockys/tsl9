/* Readable C for original v4.1.60 0xEE30..0xF0D0 (image base 0x8000): an on/off sequencer for the output bit that
 * flag_bf8c_toggle (0xEDF2) sends in frame (1, 9). Two drivers share the 12-byte block at RAM 0x2000BF84:
 *   - a table player (0xEE30/0xEE9A/0xEF76) stepping through ROM interval tables (ticks, alternating on/off);
 *   - a pulse counter (0xEEE0/0xF016) producing N pulses;
 * plus a free-running toggle (0xF058). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*toggle)(void);                                                 /* 0xEDF2 flag_bf8c_toggle */
    uint8_t *(*player_id)(void);                                              /* 0xBD50: byte holding the playing table id */
    uint8_t *(*pulse_busy)(void);                                             /* 0xBD46: byte "pulse counter running" */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    uint32_t (*timer_cancel)(uint32_t cb);                                    /* 0x90B0 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} bs_env_t;

typedef struct {                /* RAM 0x2000BF84 */
    uint16_t index;             /* +0 */
    uint16_t count;             /* +2 */
    const uint16_t *table;      /* +4 */
    uint8_t  level;             /* +8  (0x2000BF8C) current output bit */
    uint8_t  fast;              /* +9  pulse counter: short pulses */
    uint8_t  remaining;         /* +10 pulse counter: pulses left */
    uint8_t  pad;
} bs_state_t;

enum { CB_STEP = 0xEE30, CB_TOGGLE = 0xEDF2, CB_PULSE = 0xEEE0 };

/* ROM 0x1A430, 0x1A454, 0x1A478 (the players use 17, 17 and 53 entries; each table ends with a 0 word) */
extern const uint16_t BS_TABLE_1[18];
extern const uint16_t BS_TABLE_2[18];
extern const uint16_t BS_TABLE_3[54];
const uint16_t BS_TABLE_1[18] = { 50, 150, 50, 150, 50, 350, 50, 150, 50, 150, 50, 400, 150, 250, 150, 250, 150, 0 };
const uint16_t BS_TABLE_2[18] = { 40, 150, 40, 50, 40, 50, 200, 650, 200, 400, 40, 100, 200, 200, 200, 200, 200, 0 };
const uint16_t BS_TABLE_3[54] = { 40, 150, 40, 150, 40, 150, 40, 150, 40, 150, 200, 450, 40, 150, 40, 150, 40, 150,
                                  40, 150, 40, 150, 200, 450, 40, 50, 40, 50, 40, 50, 40, 50, 40, 50, 40, 50, 40, 50,
                                  40, 50, 40, 150, 40, 150, 40, 150, 40, 150, 150, 250, 150, 250, 150, 0 };

/* 0xEE30: timer callback of the table player. */
void bs_step(const bs_env_t *e, bs_state_t *s) {
    e->toggle();
    if (s->index >= s->count) {
        s->count = 0;
        *e->player_id() = 0;                                /* finished */
    } else {
        e->timer_start(CB_STEP, 0, s->table[s->index], 0);
    }
    s->index++;
}

/* 0xEE9A: stop the table player; returns 1 when one was running. The output is left at 0. */
uint32_t bs_stop(const bs_env_t *e, bs_state_t *s) {
    uint8_t *id = e->player_id();
    if (!*id) return 0;
    *id = 0;
    s->index = 0;
    s->count = 0;
    e->timer_cancel(CB_STEP);
    s->level = 1;
    e->toggle();
    return 1;
}

/* 0xEEE0: pulse counter callback. arg != 0 marks the end of the last pulse. */
void bs_pulse(const bs_env_t *e, bs_state_t *s, uint32_t arg) {
    uint32_t width;
    if (arg) { *e->pulse_busy() = 0; return; }
    s->level = 0;
    e->toggle();                                            /* on */
    width = s->fast ? 11u : 50u;
    e->timer_start(CB_TOGGLE, 0, width, 0);                 /* off after `width` */
    s->remaining--;
    if (s->remaining) e->timer_start(CB_PULSE, 0, s->fast ? 100u : 200u, 0);
    else              e->timer_start(CB_PULSE, 0, width, 1);
}

/* 0xEF6C */
uint8_t bs_level(const bs_state_t *s) { return s->level; }

/* 0xEF76: a call while a table is playing only stops it; otherwise start table `which` + 1 (1..3). */
void bs_play(const bs_env_t *e, bs_state_t *s, uint32_t which) {
    uint8_t *id;
    if (bs_stop(e, s)) return;
    id = e->player_id();
    *id = (uint8_t)(which + 1u);
    switch (*id) {
    case 1: s->table = BS_TABLE_1; s->count = 17; break;
    case 2: s->table = BS_TABLE_2; s->count = 17; break;
    case 3: s->table = BS_TABLE_3; s->count = 53; break;
    default: return;
    }
    s->index = 0;
    s->level = 0;
    e->timer_start(CB_STEP, 0, 20, 0);
}

/* 0xF016: start `pulses` pulses (short ones when `fast`). */
void bs_pulses(const bs_env_t *e, bs_state_t *s, uint32_t pulses, uint32_t fast) {
    s->fast = (uint8_t)fast;
    bs_stop(e, s);
    s->remaining = (uint8_t)pulses;
    *e->pulse_busy() = 1;
    e->timer_start(CB_PULSE, 0, 20, 0);
}

/* 0xF058: free-running toggle; the period comes from the top two bits of cfg[3]. */
void bs_free_run(const bs_env_t *e, bs_state_t *s, uint32_t on, uint8_t cfg3) {
    if (on) {
        uint32_t sel = cfg3 >> 6;
        e->timer_start(CB_TOGGLE, 1, sel == 1 ? 25u : sel == 3 ? 40u : 32u, 0);
    } else {
        e->timer_cancel(CB_TOGGLE);
        s->level = 1;
        e->toggle();                                        /* leaves the output at 0 */
    }
}

/* 0xF0B0 */
void bs_clear(const bs_env_t *e, bs_state_t *s) { e->fill(s, 0, 12); }

/* 0xF0C6: clears the byte at RAM 0x2000BF96 (used by the function that follows at 0xF0D0). */
void clear_bf96(uint8_t *bf96) { *bf96 = 0; }
