/* Readable C for original v4.1.60 0x10440..0x10554 (image base 0x8000): a 4-state signal-level (RSSI-style)
 * hysteresis ladder. It decodes a signed measurement from the frame, optionally fires a "signal event" when the value
 * is extreme, then advances a state machine (gp[317]) across asymmetric thresholds, emitting a dispatch code (170..176)
 * through the guarded-forward helper 0x1040E on each transition. Offline structural description only.
 *
 *   gp[320] = (((frame[6] & 0x3F) << 8) | frame[5]) - 0x2000;   // signed 16-bit level
 *   if (struct[7] < 0 && 0x10402() <= 30 && ((uint16_t)(level+249)) > 498) 0xF414();   // extreme-value notify
 *
 * State ladder (deadband +/-60; outer thresholds +/-200, +/-450, +/-900):
 *   deadband (|level|<=60): if state!=0 -> state=0, dispatch(170)
 *   out of band, state 0:   level<-200 -> state=1,dispatch(171);  level>200 -> state=1,dispatch(174)
 *   out of band, state 1:   level<-450 -> state=2,dispatch(172);  level>450 -> state=2,dispatch(175)
 *   after any dispatch (recheck): if state==2 and level<-900 -> state=3,dispatch(173);
 *                                 if state==2 and level> 900 -> state=3,dispatch(176) */
#include <stdint.h>

typedef struct {
    uint32_t (*c10402)(void);        /* 0x10402 */
    void (*notify_f414)(void);       /* 0xF414 */
    void (*dispatch_1040e)(uint32_t code);  /* 0x1040E */
    const uint8_t *frame;            /* measurement frame (a0) */
    const uint8_t *st;               /* *(gp+84) connection struct */
    int16_t *gp320;                  /* &gp[320] (level) */
    uint8_t *gp317;                  /* &gp[317] (state) */
} rh_env_t;

static void recheck(const rh_env_t *e, int level) {
    if (*e->gp317 != 2)
        return;
    if (level < -900) { *e->gp317 = 3; e->dispatch_1040e(173); }
    else if (level > 900) { *e->gp317 = 3; e->dispatch_1040e(176); }
}

void rssi_hysteresis_10440(const rh_env_t *e) {
    int raw = ((e->frame[6] & 0x3F) << 8) | e->frame[5];
    int16_t level = (int16_t)(raw - 0x2000);
    *e->gp320 = level;

    if ((int8_t)e->st[7] < 0 && e->c10402() <= 30 &&
        (uint16_t)(level + 249) > 498)
        e->notify_f414();

    uint8_t st = *e->gp317;
    if (level >= -60 && level <= 60) {            /* deadband */
        if (st != 0) {
            *e->gp317 = 0;
            e->dispatch_1040e(170);
            recheck(e, level);
        }
    } else if (st == 0) {
        if (level < -200) { *e->gp317 = 1; e->dispatch_1040e(171); recheck(e, level); }
        else if (level > 200) { *e->gp317 = 1; e->dispatch_1040e(174); recheck(e, level); }
    } else if (st == 1) {
        if (level < -450) { *e->gp317 = 2; e->dispatch_1040e(172); recheck(e, level); }
        else if (level > 450) { *e->gp317 = 2; e->dispatch_1040e(175); recheck(e, level); }
    } else {                                      /* state 2 or 3 */
        recheck(e, level);
    }
}
