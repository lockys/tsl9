/* Readable C for original v4.1.60 0x109C4..0x10C34 (image base 0x8000): three more field-adjust handlers that run
 * while the timed flag at RAM 0x2000BFB8 is set, two id decoders that feed id_feed (0x106C0), and the router at
 * 0x10B60 that picks a mode from the 16-bit value in the first two frame bytes. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*keepalive)(uint32_t pred_addr, const uint8_t *frame);          /* 0x1083C mode_keepalive */
    void     (*frame_send)(const uint8_t *frame);                             /* 0x12A08 */
    void     (*id_feed)(uint32_t id);                                         /* 0x106C0 */
    void     (*mode_vote)(uint8_t *count, uint32_t limit, uint32_t mode, uint32_t pred_addr, const uint8_t *frame); /* 0x107C6 */
    void     (*fill)(void *dst, uint32_t value, uint32_t len);                /* provider table 0x40000 + 72 */
} fr_env_t;

typedef struct {
    uint8_t  vote[6];       /* GP+322..327: per-frame-type vote counters */
    uint8_t  ba2e_sel;      /* RAM 0x2000BFC4: selects which byte table 0x10A16 uses */
    uint8_t  timed_flag;    /* RAM 0x2000BFB8 */
} fr_state_t;

/* predicate addresses, passed opaquely to keepalive/mode_vote */
enum { PRED_1056E = 0x1056E, PRED_1059C = 0x1059C, PRED_105C4 = 0x105C4, PRED_105D0 = 0x105D0, PRED_105EC = 0x105EC,
       PRED_1069E = 0x1069E };

/* ROM 0x1A518 / 0x1A528 / 0x1A538: byte for frame[3], indexed by the new frame[4] (= (old+1) % 15). */
extern const uint8_t FR_TAB_A[16];
extern const uint8_t FR_TAB_B[16];
extern const uint8_t FR_TAB_C[16];
const uint8_t FR_TAB_A[16] = { 34, 127, 152, 197, 75, 22, 241, 172, 240, 173, 74, 23, 153, 196, 35, 0 };
const uint8_t FR_TAB_B[16] = { 149, 200, 47, 114, 252, 161, 70, 27, 71, 26, 253, 160, 46, 115, 148, 0 };
const uint8_t FR_TAB_C[16] = { 252, 161, 70, 27, 149, 200, 47, 114, 46, 115, 148, 201, 71, 26, 253, 0 };

/* 0x109C4: frame accepted by pred_105D0 and timed_flag set -> frame[3] = 2, resend. */
void adjust_105d0(const fr_env_t *e, const fr_state_t *s, uint8_t *f) {
    if (!e->keepalive(PRED_105D0, f) || !s->timed_flag) return;
    f[3] = 2;
    e->frame_send(f);                                   /* tail call */
}

/* 0x10A00: timed_flag set -> frame[6] = 8, resend (no predicate). */
void adjust_a00(const fr_env_t *e, const fr_state_t *s, uint8_t *f) {
    if (!s->timed_flag) return;
    f[6] = 8;
    e->frame_send(f);                                   /* tail call */
}

/* 0x10A16: frame accepted by pred_105EC and timed_flag set -> step frame[4], set frame[5] = 48, and fill frame[3]
 * (and sometimes frame[6..10]) from one of the three ROM tables depending on ba2e_sel and the old frame[6..7]. */
void adjust_105ec(const fr_env_t *e, const fr_state_t *s, uint8_t *f) {
    uint8_t idx;
    if (!e->keepalive(PRED_105EC, f) || !s->timed_flag) return;
    idx = (uint8_t)((f[4] + 1u) % 15u);
    f[5] = 48;
    f[4] = idx;
    if (s->ba2e_sel) {
        f[3] = FR_TAB_A[idx];
        f[6] = 0x2B; f[7] = 0x2E; f[8] = 0; f[9] = 0; f[10] = 0;
    } else if (!((uint32_t)f[6] | ((uint32_t)f[7] << 8))) {
        f[3] = FR_TAB_B[idx];
    } else {
        f[3] = FR_TAB_C[idx];
        f[6] = 0x5D; f[7] = 0x59; f[8] = 0; f[9] = 0; f[10] = 0;
    }
    e->frame_send(f);                                   /* tail call */
}

/* 0x10AC6: frame bits -> id 82..87 (priority order), then feed it. */
void id_from_frame_a(const fr_env_t *e, const uint8_t *f) {
    uint32_t id = (f[3] & 0x40) ? 83u : (f[4] & 0x20) ? 84u : (f[3] & 0x80) ? 85u : (f[4] & 0x10) ? 86u
                : (f[3] & 0x10) ? 87u : 82u;
    e->id_feed(id);                                     /* tail call */
}

/* 0x10B0A: a second bit layout; also latches ba2e_sel = 1. */
void id_from_frame_b(const fr_env_t *e, fr_state_t *s, const uint8_t *f) {
    uint32_t id;
    s->ba2e_sel = 1;
    id = (f[4] & 0x40) ? 87u : (f[5] & 0x01) ? 86u : (f[5] & 0x02) ? 84u : !(f[5] & 0x04) ? 82u
       : (f[4] & 0x10) ? 83u : !(f[4] & 0x20) ? 82u : 85u;
    e->id_feed(id);                                     /* tail call */
}

/* 0x10B60: pick a mode from the leading 16-bit frame value. Each type votes on its own counter; 540 votes twice. */
void frame_router(const fr_env_t *e, fr_state_t *s, uint8_t *f) {
    uint32_t type = (uint32_t)f[0] | ((uint32_t)f[1] << 8);
    switch (type) {
    case 820:
    case 1001: e->mode_vote(&s->vote[0], 3, 1, PRED_1069E, f); break;   /* GP+322 */
    case 1176: e->mode_vote(&s->vote[1], 4, 6, PRED_1059C, f); break;   /* GP+323 */
    case 393:  e->mode_vote(&s->vote[2], 10, 4, PRED_105D0, f); break;  /* GP+324 */
    case 929:  e->mode_vote(&s->vote[3], 10, 5, PRED_105EC, f); break;  /* GP+325 */
    case 540:
        e->mode_vote(&s->vote[4], 10, 2, PRED_1056E, f);               /* GP+326 */
        e->mode_vote(&s->vote[5], 10, 3, PRED_105C4, f);               /* GP+327 */
        break;
    default: break;
    }
}

/* 0x10C1E: clears the 20-byte mode-state block at RAM 0x2000BFB4 (covers timed_flag and ba2e_sel, not the votes). */
void router_clear(const fr_env_t *e, void *mode_block) { e->fill(mode_block, 0, 20); }
