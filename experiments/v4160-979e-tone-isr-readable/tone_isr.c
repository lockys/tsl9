/* Readable C for original v4.1.60 0x979E..0x9958 (image base 0x8000): timer interrupt that plays a tone sequence built
 * by the profile builders (0x93AA..0x9792). State block S (0x2000BEBC) as in profile.c:
 *   u32 deadline @+0, u8 enabled/volume @+4, u8 phase @+5, u8 index @+6, u16 repeat_delay @+8, u32 done_cb @+12, u16* seq @+16.
 * Timer registers (16-bit) at 0x40000400: status @+16 (bit0 = tick), period @+44 (0x42C), duty @+60 (0x43C).
 * Phases: 0 start tone, 1 silence, 2 next entry / end, 3 finished. Ends with mret (interrupt return). */
#include <stdint.h>

typedef struct {
    uint32_t deadline;
    uint8_t  enabled, phase, index, pad7;
    uint16_t repeat_delay, pad10;
    void   (*done_cb)(uint32_t);
    uint16_t *seq;
} tone_t;

typedef struct { volatile uint16_t status, period, duty; } tone_hw_t;       /* +16, +44, +60 of 0x40000400 */

typedef struct {
    uint32_t (*now)(void);                 /* 0x81B0 */
    void     (*free_seq)(void *p);         /* *(0x40068) */
    void     (*hw_stop)(void);             /* 0x93EE */
} tone_env_t;

#define DUTY_MAX 200u
#define CLOCK_HZ 1000000u

void tone_isr(const tone_env_t *e, tone_t *s, tone_hw_t *hw, uint8_t cfg2) {
    if (!(hw->status & 1u)) return;
    hw->status = (uint16_t)(hw->status & ~1u);
    if (e->now() < s->deadline) return;
    const uint16_t *ent;
    switch (s->phase) {
    case 0: {                                   /* start the tone: period from frequency, duty from volume */
        ent = s->seq + (uint32_t)s->index * 3u;
        hw->period = (uint16_t)(ent[0] ? (int32_t)(CLOCK_HZ / ent[0]) - 1 : -2);   /* signed div by 0 gives -1 on this core */
        uint16_t duty = s->enabled ? DUTY_MAX : cfg2;
        hw->duty = duty;
        if (hw->duty > DUTY_MAX) hw->duty = DUTY_MAX;
        ent = s->seq + (uint32_t)s->index * 3u;
        s->deadline = e->now() + ent[1];        /* tone duration */
        s->phase++;
        return;
    }
    case 1:                                     /* silence between tones */
        hw->duty = 0;
        ent = s->seq + (uint32_t)s->index * 3u;
        s->deadline = e->now() + ent[2];
        s->phase++;
        return;
    case 2:
        s->index++;
        if (s->seq[(uint32_t)s->index * 3u] != 0) { s->phase = 0; return; }   /* next entry */
        if (s->seq) { e->free_seq(s->seq); s->seq = 0; }                        /* end of sequence */
        if (s->repeat_delay) {
            s->deadline = e->now() + s->repeat_delay;
            s->repeat_delay = 0;
            s->phase++;
            return;
        }
        e->hw_stop();
        return;
    case 3:
        e->hw_stop();
        if (s->done_cb) { void (*cb)(uint32_t) = s->done_cb; s->done_cb = 0; cb(0); }
        s->enabled = 0;
        return;
    default:
        return;
    }
}
