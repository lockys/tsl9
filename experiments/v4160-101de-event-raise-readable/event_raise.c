/* Readable C for original v4.1.60 0x101DE..0x10274 (image base 0x8000): raise a deferred-work event. Given an event
 * type (0..3) it checks the matching capability bit in the connection struct (*(gp+84)); if enabled it sets the
 * pending-work flag gp[304+type], runs the event's immediate handler, then tail-calls the deferred pump 0x1016E.
 *   type 0: if (struct[3] & 0xC0) { gp[304]=1; 0xBD6E();     }
 *   type 1: if (struct[1] & 0x03) { gp[305]=1; 0xCC8C(1, 0); }
 *   type 2: if (struct[6] & 0x20) { gp[306]=1; 0xF688(1, 1); }
 *   type 3: if (struct[7] & 0x40) { gp[307]=1; 0xF6BA(1, 1); }
 *   then tail-call 0x1016E();   // drive the pump
 *   (unknown type, or capability bit clear -> return without raising)
 * This is the producer side of the pump 0x1016E (v4160-1016e-*). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*work_bd6e)(uint32_t a0);                  /* 0xBD6E */
    void (*work_cc8c)(uint32_t a0, uint32_t a1);     /* 0xCC8C */
    void (*work_f688)(uint32_t a0, uint32_t a1);     /* 0xF688 */
    void (*work_f6ba)(uint32_t a0, uint32_t a1);     /* 0xF6BA */
    void (*pump_1016e)(void);                        /* 0x1016E (tail) */
    const uint8_t *st;                               /* *(gp+84) */
    uint8_t *gp304;                                  /* &gp[304] (flags 304..307) */
} er_env_t;

void event_raise_101de(const er_env_t *e, uint32_t type) {
    uint8_t cond;
    switch (type) {
        case 0: cond = e->st[3] & 0xC0u; break;
        case 1: cond = e->st[1] & 0x03u; break;
        case 2: cond = e->st[6] & 0x20u; break;
        case 3: cond = e->st[7] & 0x40u; break;
        default: return;
    }
    if (cond == 0)
        return;

    e->gp304[type] = 1;
    switch (type) {
        case 0: e->work_bd6e(1);    break;
        case 1: e->work_cc8c(1, 0); break;
        case 2: e->work_f688(1, 1); break;
        case 3: e->work_f6ba(1, 1); break;
    }
    e->pump_1016e();   /* tail call */
}
