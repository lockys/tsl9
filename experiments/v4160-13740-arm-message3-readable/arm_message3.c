/* Readable C for original v4.1.60 0x13740..0x137BE (image base 0x8000): a two-parameter sibling of 0x13660/0x136D0.
 * Allocates a 12-byte message object, fills its header (id, type 0xB9, a payload word chosen by `sel`, and the
 * constant 256), then picks the schedule delay: if `force` is nonzero the delay is 100 and the trigger is skipped;
 * otherwise it arms the pending-clear trigger (0x135E6) and uses delay 100 when it fired, else 10. It schedules the
 * delivery callback 0x13F36 with the object as context, finalizes via provider +104 on success, and returns 0 on any
 * allocation/schedule failure. Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void   *(*alloc)(uint32_t n);                                       /* +112 */
    void   *(*finalize)(void *obj);                                     /* +104 */
    int     (*arm_trigger)(void);                                       /* 0x135E6 */
    void   *(*schedule)(void (*fn)(void *), uint32_t a1, uint32_t delay, void *ctx);  /* 0x9124 */
    void    (*deliver)(void *ctx);                                      /* 0x13F36 */
} am3_env_t;

/* msg layout (12 bytes): +0 id(u16), +2 type(u8), +4 payload(u32), +8 flags(u16) */
void *arm_message3(const am3_env_t *e, uint16_t id, uint32_t sel, uint32_t force,
                   uint32_t gp100, uint32_t gp104) {
    uint8_t *m = (uint8_t *)e->alloc(12);
    if (m == NULL)
        return NULL;

    *(uint16_t *)(m + 0) = id;
    m[2] = 0xB9;
    *(uint32_t *)(m + 4) = (sel != 0) ? gp104 : gp100;   /* payload selected by sel */
    *(uint16_t *)(m + 8) = 256;

    uint32_t delay;
    if (force != 0)
        delay = 100;                      /* forced: no trigger */
    else
        delay = e->arm_trigger() ? 100u : 10u;

    if (e->schedule(e->deliver, 0, delay, m) == NULL)
        return NULL;

    return e->finalize(m);                /* tail call provider +104 */
}
