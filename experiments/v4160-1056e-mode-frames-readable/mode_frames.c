/* Readable C for original v4.1.60 0x1056E..0x109C4 (image base 0x8000): frame predicates, the "mode" selector at
 * 0x1074C with its helpers, a periodic frame generator and two handlers that adjust fields of a matching frame
 * while the timed flag at RAM 0x2000BFB8 is set. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0);       /* jal/tail to `addr`, returns a0 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    uint32_t (*timer_cancel)(uint32_t cb);              /* 0x90B0 */
    uint8_t  (*frame_sum_skip)(const uint8_t *frame, uint32_t skip);          /* 0xED00 */
    void     (*frame_send)(const uint8_t *frame);       /* 0x12A08 */
    void     (*press_track)(uint32_t cur, uint32_t none, void *state);        /* 0xEBAC */
    void     (*variant_request_clear)(void);            /* 0x10032 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} mo_env_t;

typedef struct {
    uint8_t miss_count;     /* RAM 0x2000BFB4 */
    uint8_t mode;           /* RAM 0x2000BFB5 */
    uint8_t pad[2];
    uint8_t timed_flag;     /* RAM 0x2000BFB8 (first byte of a 12-byte block; +4 is the press tracker state) */
    uint8_t pad2[3];
    uint8_t tracker[8];     /* RAM 0x2000BFBC */
    uint8_t gen_counter;    /* GP+328 */
} mo_state_t;

enum { CB_FLAG_END = 0x1061C, CB_GEN = 0x10630, CB_ID_RELEASE = 0x106E0, CB_MODE0 = 0x107C0, CB_9B36 = 0x9B36 };

typedef uint32_t (*mo_pred_t)(const uint8_t *frame);

static uint32_t u16le(const uint8_t *p) { return (uint32_t)p[0] | ((uint32_t)p[1] << 8); }

/* ---- predicates on a 12-byte frame --------------------------------------------------------------------------------- */
uint32_t pred_1056e(const uint8_t *f) { return (f[3] == 9 || f[3] == 10) && !u16le(f + 4) && !u16le(f + 6) && !f[8]; }
uint32_t pred_1059c(const uint8_t *f) { return !f[3] && !u16le(f + 4) && !u16le(f + 6) && !u16le(f + 8) && !f[10]; }
uint32_t pred_105c4(const uint8_t *f) { return f[3] == 4; }
uint32_t pred_105d0(const uint8_t *f) { return !f[7] && !u16le(f + 8) && !f[10]; }
uint32_t pred_105ec(const uint8_t *f) { return f[4] <= 14 && (f[5] == 16 || f[5] == 48 || f[5] == 32 || f[5] == 244); }

/* 0x1069E: frame[10] holds the sum of the other bytes */
uint32_t sum10_ok(const mo_env_t *e, const uint8_t *f) { return f[10] == e->frame_sum_skip(f, 7); }

/* ---- timed flag ---------------------------------------------------------------------------------------------------- */
/* 0x1061C */
void timed_flag_end(const mo_env_t *e, mo_state_t *s) { s->timed_flag = 0; e->timer_cancel(CB_FLAG_END); }

/* 0x10816: set the flag for `seconds` * 1000 ticks (0 counts as 1) */
void timed_flag_start(const mo_env_t *e, mo_state_t *s, uint32_t seconds) {
    if (!seconds) seconds = 1;
    s->timed_flag = 1;
    e->timer_start(CB_FLAG_END, 0, seconds * 1000u, 0);
}

/* ---- periodic generator -------------------------------------------------------------------------------------------- */
/* ROM 0x1A4E4: byte for frame[10] by the counter nibble of frame[9] (used by 0x108D8, value 10 in frame[3]).
 * ROM 0x1A4F4: two rows of { frame[3] value, 16 bytes for frame[10] by counter }; row 1 is used while timed_flag. */
extern const uint8_t MO_TAIL_A[16];
extern const uint8_t MO_GEN_ROWS[2][17];
const uint8_t MO_TAIL_A[16] = { 210, 107, 189, 4, 12, 181, 99, 218, 115, 202, 28, 165, 173, 20, 194, 123 };
const uint8_t MO_GEN_ROWS[2][17] = {
    {  9, 245, 76, 154, 35, 43, 146, 68, 253, 84, 237, 59, 130, 138, 51, 229, 92 },
    { 10, 210, 107, 189, 4, 12, 181, 99, 218, 115, 202, 28, 165, 173, 20, 194, 123 },
};

/* 0x10630: build and send one frame { 0x1C, 0x02, len 8, value, 0 x5, counter << 4, tail, 0 }. */
void gen_tick(const mo_env_t *e, mo_state_t *s) {
    const uint8_t *row = MO_GEN_ROWS[s->timed_flag != 0];
    uint8_t f[12] = { 0x1C, 0x02, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    f[3] = row[0];
    f[9] = (uint8_t)(s->gen_counter << 4);
    f[10] = row[1 + s->gen_counter];
    s->gen_counter = (s->gen_counter + 1u) & 15u;
    e->frame_send(f);
}

/* ---- id source feeding the press tracker --------------------------------------------------------------------------- */
/* 0x106C0: id 82 means "none"; disabled by cfg[8] bit 7 */
void id_feed(const mo_env_t *e, mo_state_t *s, uint32_t id, uint8_t cfg8) {
    if (cfg8 & 0x80) return;
    e->press_track(id, 82, s->tracker);                 /* tail call */
}
/* 0x106E0 */
void id_release(const mo_env_t *e, mo_state_t *s, uint8_t cfg8) { id_feed(e, s, 82, cfg8); }

/* 0x10870: frame bits -> id 83..87 (priority order), released automatically after 600 ticks */
void id_from_frame(const mo_env_t *e, mo_state_t *s, const uint8_t *f, uint8_t cfg8) {
    uint32_t id = (f[3] & 0x10) ? 83u : (f[3] & 0x04) ? 84u : (f[3] & 0x40) ? 85u : (f[3] & 0x01) ? 86u
                : (f[4] & 0x01) ? 87u : 82u;
    if (id != 82) e->timer_start(CB_ID_RELEASE, 0, 600, 0);
    id_feed(e, s, id, cfg8);                            /* tail call */
}

/* ---- mode ---------------------------------------------------------------------------------------------------------- */
/* 0x106E8 */
void miss_count_bump(const mo_env_t *e, mo_state_t *s) { if (!e->call(0x828C, 0)) s->miss_count++; }

/* 0x1074C */
void mode_set(const mo_env_t *e, mo_state_t *s, uint32_t mode) {
    e->call(0xD272, 0);
    e->call(0xB0FC, 0);
    e->call(0x820C, 0);
    e->variant_request_clear();
    s->miss_count = 0;
    s->mode = (uint8_t)mode;
    e->call(0x12B24, (uint8_t)mode);
    if (mode) e->timer_start(CB_9B36, 1, 500, 0);
    e->call(0x13D48, 0);
    if (mode == 6) e->timer_start(CB_GEN, 1, 20, 0);    /* tail call */
}
/* 0x107C0 */
void mode_clear(const mo_env_t *e, mo_state_t *s) { mode_set(e, s, 0); }

/* 0x1070A */
void mode_reset_all(const mo_env_t *e, mo_state_t *s) {
    e->variant_request_clear();
    timed_flag_end(e, s);
    e->fill(&s->timed_flag, 0, 12);
    e->call(0x9AF0, 0);
    e->timer_cancel(CB_9B36);
    e->timer_cancel(CB_MODE0);                          /* tail call */
}

/* 0x107C6: count consecutive frames accepted by `pred`; at `limit` select `mode`. */
void mode_vote(const mo_env_t *e, mo_state_t *s, uint8_t *count, uint32_t limit, uint32_t mode, mo_pred_t pred,
               const uint8_t *frame) {
    uint8_t c;
    if (!pred(frame)) { *count = 0; return; }
    c = (uint8_t)(*count + 1u);
    if (c < limit) { *count = c; return; }
    *count = 0;
    e->call(0x820C, 0);
    mode_set(e, s, mode);                               /* tail call */
}

/* 0x1083C: a frame accepted by `pred` keeps the current mode alive for another 2000 ticks. */
uint32_t mode_keepalive(const mo_env_t *e, mo_pred_t pred, const uint8_t *frame) {
    uint32_t r = pred(frame);
    if (r) { e->call(0x820C, 0); e->timer_start(CB_MODE0, 0, 2000, 0); }
    return r;
}

/* 0x10936 */
uint32_t keepalive_1059c(const mo_env_t *e, const uint8_t *f) { return mode_keepalive(e, pred_1059c, f); }

/* ---- field adjustment while timed_flag is set ---------------------------------------------------------------------- */
/* 0x108D8: frame[3] = 10, counter nibble + 1, tail byte from MO_TAIL_A; then resend. */
void adjust_1056e(const mo_env_t *e, const mo_state_t *s, uint8_t *f) {
    if (!mode_keepalive(e, pred_1056e, f) || !s->timed_flag) return;
    f[3] = 10;
    f[9] = (uint8_t)(f[9] + 16u);
    f[10] = MO_TAIL_A[f[9] >> 4];
    e->frame_send(f);                                   /* tail call */
}

/* 0x10944: add 200 to the two big-endian 16-bit fields at frame[4] and frame[6], 25 to frame[8]; then resend. */
void adjust_105c4(const mo_env_t *e, const mo_state_t *s, uint8_t *f) {
    uint32_t a, b;
    if (!mode_keepalive(e, pred_105c4, f) || !s->timed_flag) return;
    a = (((uint32_t)f[4] << 8) | f[5]) + 200u;
    b = (((uint32_t)f[6] << 8) | f[7]) + 200u;
    f[4] = (uint8_t)(a >> 8); f[5] = (uint8_t)a;
    f[6] = (uint8_t)(b >> 8); f[7] = (uint8_t)b;
    f[8] = (uint8_t)(f[8] + 25u);
    e->frame_send(f);                                   /* tail call */
}
