/* Readable C for original v4.1.60 0x1016E..0x101DC (image base 0x8000): the deferred-work pump. If the system is busy
 * it reschedules itself; otherwise it drains four pending-work flags, clearing each and dispatching its handler.
 *   if (0xB6A8() != 0) { reschedule self via 0x9124(&0x1016E, 0, 100, 0); return; }   // busy: try again in 100 ticks
 *   if (gp[304]) { gp[304] = 0; 0xBD6E(); }
 *   if (gp[305]) { gp[305] = 0; 0xCC8C(0, 0); }
 *   if (gp[306]) { gp[306] = 0; 0xF688(0, 0); }
 *   if (gp[307]) { gp[307] = 0; 0xF6BA(0, 0); }   // tail call
 * The self pointer is PC-relative (auipc 0x10182 - 20). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*busy_b6a8)(void);                                       /* 0xB6A8 */
    void (*reschedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void (*work_bd6e)(void);                                           /* 0xBD6E (flag 304) */
    void (*work_cc8c)(uint32_t a0, uint32_t a1);                       /* 0xCC8C (flag 305) */
    void (*work_f688)(uint32_t a0, uint32_t a1);                       /* 0xF688 (flag 306) */
    void (*work_f6ba)(uint32_t a0, uint32_t a1);                       /* 0xF6BA (flag 307, tail) */
    void *self_1016e;                                                  /* &0x1016E */
    uint8_t *gp304;                                                    /* &gp[304] (flags 304..307) */
} dp_env_t;

void deferred_pump_1016e(const dp_env_t *e) {
    if (e->busy_b6a8() != 0) {
        e->reschedule_9124(e->self_1016e, 0, 100, 0);
        return;
    }

    uint8_t *f = e->gp304;
    if (f[0]) { f[0] = 0; e->work_bd6e(); }
    if (f[1]) { f[1] = 0; e->work_cc8c(0, 0); }
    if (f[2]) { f[2] = 0; e->work_f688(0, 0); }
    if (f[3]) { f[3] = 0; e->work_f6ba(0, 0); }   /* tail call */
}
