/* Readable C for original v4.1.60 0xA054..0xA204 (image base 0x8000): per-frame handler for a 12-byte received frame.
 * Offline structural description only. It keeps a small state machine in GP bytes and, under conditions, sends a modified
 * copy of the received frame: a 12-bit field (bytes 5..6) is replaced from a small table, the rolling counter nibble of
 * byte 9 is incremented, and byte 10 is recomputed as a checksum over bytes 0..6 (0xED00).
 *
 * GP state: 170 mode_a, 175 armed, 176 table index (0..3), 177 active.
 * Selector bytes read through small leaf functions: 0x8202 enabled flag, 0x81DE (cfg[5]&3)+1, 0x8440 gate (GP+364),
 * 0x81F8 mode byte, 0x81EE preset byte. */
#include <stdint.h>

typedef struct {
    uint32_t (*precheck)(void);                                    /* 0x1069E */
    uint32_t (*enabled)(void);                                     /* 0x8202 */
    uint32_t (*level)(void);                                       /* 0x81DE */
    uint32_t (*gate)(void);                                        /* 0x8440 */
    uint32_t (*mode)(void);                                        /* 0x81F8 */
    uint32_t (*preset)(void);                                      /* 0x81EE */
    void     (*copy)(void *dst, const void *src, uint32_t n);      /* *(0x4004C) */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*timer_cancel)(uint32_t cb);                         /* 0x90B0 */
    uint8_t  (*checksum)(const uint8_t *p, uint32_t n);            /* 0xED00 */
    void     (*send)(const uint8_t *frame);                        /* 0x12A08 */
} fr_env_t;

typedef struct { uint8_t mode_a, armed, index, active; } fr_state_t;      /* GP+170, 175, 176, 177 */

enum { CB_CLEAR_ARMED = 0x9F74, CB_REPEAT = 0xA2EA };
static const uint16_t OFFSETS[4] = { 150, 180, 65386, 65356 };             /* BIN 0x1AB48: +/-150, +/-180 relative to 2050 */

void frame_handler(const fr_env_t *e, fr_state_t *s, const uint8_t *msg) {
    if (!e->precheck()) return;
    uint32_t cond_a = 0;
    if (e->enabled()) cond_a = ((msg[9] & 0xE0u) == 0x40u);
    uint32_t cond_b = 1;
    if (!(e->level() & 2u)) cond_b = (msg[11] != 2u);
    if (s->active != cond_a) {
        s->active = (uint8_t)cond_a; s->armed = (uint8_t)cond_a;
        if (!cond_a) {
            s->mode_a = 0;
            e->timer_cancel(CB_CLEAR_ARMED); e->timer_cancel(CB_REPEAT);
        } else if (cond_b) {
            e->timer_start(CB_CLEAR_ARMED, 0, 6000, 0);
        }
    }
    if (!e->gate() || !cond_a || !cond_b) return;
    uint8_t f[12];
    e->copy(f, msg, 12);
    uint32_t mode = e->mode() & 0xFFu;
    if (s->mode_a == mode) {
        if (!mode && !s->armed) return;
    } else {
        s->mode_a = (uint8_t)mode;
        s->index = (uint8_t)((s->index + 1u) & 3u);
        if (!mode) { e->timer_cancel(CB_REPEAT); if (!s->armed) return; }
        else e->timer_start(CB_REPEAT, 1, 2000, 0);
    }
    uint32_t cur = ((uint32_t)(f[5] & 15u) << 8 | f[6]);
    if ((uint16_t)(cur - 1961u) > 178u) return;
    uint16_t v;
    uint32_t preset = e->preset();
    if (preset == 1) v = 1960;
    else if (preset == 2) v = (uint16_t)(0x1000u - 1956u);
    else v = (uint16_t)(OFFSETS[s->index] + 2050u);
    f[6] = (uint8_t)v;
    f[5] = (uint8_t)((f[5] & 0xF0u) | ((v >> 8) & 15u));
    f[7] = (uint8_t)((f[7] & 63u) | 64u);
    f[9] = (uint8_t)((f[9] & 0xF0u) | ((f[9] + 1u) & 15u));
    f[10] = e->checksum(f, 7);
    e->send(f);
}
