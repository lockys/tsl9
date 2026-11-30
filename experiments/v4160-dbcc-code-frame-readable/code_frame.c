/* Readable C for original v4.1.60 0xDBCC..0xDEF2 (image base 0x8000): applies the pending `code` (BF6E, 1..24) to an
 * outgoing 12-byte frame through a 24-entry jump table, then clears the code and sends the frame.
 * Offline structural description only. RAM: BF6E `code`, BF6F..BF73 five selector bytes `sel[0..4]`, BF80 `cmd`, BF68 `bit`. */
#include <stdint.h>

typedef struct {
    uint32_t (*kind_class)(uint32_t x, uint32_t cb);                /* 0xD90E */
    uint32_t (*kind_arm)(uint32_t cb);                              /* 0xD8E2 */
    void     (*send)(const uint8_t *f);                             /* 0x12A08 tail */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 tail */
    uint32_t (*metric)(void);                                       /* 0x10402 */
    uint32_t (*f822)(void);                                         /* 0xF822 */
    void     (*f818)(uint32_t v);                                   /* 0xF818 */
    void     (*cmd_dispatch)(uint32_t v);                           /* 0xD810 */
    void     (*profile_set)(uint32_t idx);                          /* 0x9454 tail */
    void     (*pattern0)(uint32_t v);                               /* 0x9508 tail */
} cf_env_t;

#define SETM(b, mask, val) ((uint8_t)(((b) & ~(uint32_t)(mask)) | ((uint32_t)(val) & (uint32_t)(mask))))
enum { CB20 = 0xD7A4, CB21 = 0xD7B0, CB22 = 0xD7BC, CB23 = 0xD7C8 };   /* setters of code 20..23 */

static uint32_t class3(uint32_t v) {                 /* same mapping as 0xD90E's kind 7/8 branch */
    if (v == 1u) return 6;
    if (v == 0u) return 3;
    return 2u + ((uint8_t)(v - 3u) > 1u);
}

/* 0xDBCC */
void code_apply(const cf_env_t *e, uint8_t *code, const uint8_t sel[5], uint32_t kind, uint8_t *m) {
    uint32_t c = *code, r;
    if (!c) return;
    switch (c) {
    case 1:  r = e->kind_class(sel[0], CB20); m[3] = SETM(m[3], 0xE0, r << 5); break;
    case 2:  m[3] = SETM(m[3], 0xE0, 0xC0); break;
    case 3:  r = e->kind_arm(CB20); m[3] = SETM(m[3], 0xE0, r << 5); break;
    case 4:  r = e->kind_class(sel[1], CB21); m[4] = SETM(m[4], 7, r); break;
    case 5:  m[4] = SETM(m[4], 7, 6); break;
    case 6:  r = e->kind_arm(CB21); m[4] = SETM(m[4], 7, r); break;
    case 7:  r = e->kind_class(sel[2], CB22); m[4] = SETM(m[4], 0x38, r << 3); break;
    case 8:  m[4] = SETM(m[4], 0x38, 0x30); break;
    case 9:  r = e->kind_arm(CB22); m[4] = SETM(m[4], 0x38, r << 3); break;
    case 10: r = e->kind_class(sel[3], CB23); m[4] = SETM(m[4], 0xC0, r << 6); m[5] = SETM(m[5], 1, r >> 2); break;
    case 11: m[4] = SETM(m[4], 0xC0, 0x80); m[5] |= 1u; break;
    case 12: r = e->kind_arm(CB23); m[4] = SETM(m[4], 0xC0, r << 6); m[5] = SETM(m[5], 1, r >> 2); break;
    case 13: m[3] = SETM(m[3], 0xE0, 0xC0); m[4] = 0xB6; m[5] = SETM(m[5], 15, 13); break;
    case 14: m[3] = SETM(m[3], 0xE0, 0x60); m[4] = 0xDB; m[5] = SETM(m[5], 1, 0); break;
    case 15: m[3] = SETM(m[3], 0xE0, 0x40); m[4] = 0x92; m[5] = SETM(m[5], 15, 4); break;
    case 16: case 17:
        r = ((uint8_t)(kind - 7u) > 1u) ? 3u : class3(sel[2]);
        if (c == 16u) m[4] = SETM(m[4], 7, r);
        m[4] = (uint8_t)((m[4] & 7u) | ((r & 7u) << 3) | ((r & 3u) << 6));
        m[5] = SETM(m[5], 1, r >> 2);
        break;
    case 18: m[4] = SETM(m[4], 0xF8, 0xB0); m[5] |= 1u; break;
    case 19: m[4] = (uint8_t)((m[4] & 0xC7u) | 0xD8u); m[5] = SETM(m[5], 1, 0); break;
    case 20: m[3] = SETM(m[3], 0xE0, 0x60); break;
    case 21: m[4] = SETM(m[4], 7, 3); break;
    case 22: m[4] = SETM(m[4], 0x38, 0x18); break;
    case 23: m[4] |= 0xC0u; m[5] = SETM(m[5], 1, 0); break;
    case 24: m[5] = SETM(m[5], 14, class3(sel[4]) << 1); break;
    default: break;
    }
    *code = 0;
    e->send(m);
}

/* 0xDE82: if a command is pending, schedule the dispatcher (0xD810) after `delay`. */
void cmd_schedule(const cf_env_t *e, const uint8_t *cmd, uint32_t delay) { if (*cmd) e->timer_start(0xD810u, 0, delay, 0); }

/* 0xDEA0 */
void cmd_request(const cf_env_t *e, uint8_t *cmd, uint32_t v) {
    if (e->metric()) { e->pattern0(0); return; }
    *cmd = (uint8_t)v;
    if (e->f822()) e->cmd_dispatch(0);
    else e->f818(2);
    e->profile_set(1);
}
uint32_t get_bit(const uint8_t *bit) { return *bit; }                 /* 0xDEE2 */
void cmd_request_25(const cf_env_t *e, uint8_t *cmd) { cmd_request(e, cmd, 25); }   /* 0xDEEC */
