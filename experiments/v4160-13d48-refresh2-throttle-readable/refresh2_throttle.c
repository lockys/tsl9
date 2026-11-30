/* Readable C for original v4.1.60 0x13D48..0x13DD2 (image base 0x8000): the 0x13346 counterpart of 0x13C4E. First
 * arms the pending-clear trigger (0x135E6). If a table slot (0x2000C794) has a valid id and its flag byte (+5 for slot
 * 0, +9 for slot 1) is 0, then: if the trigger fired, schedule a status build (0x13346, delay 100); otherwise rate-
 * limit via gp[344] -- if fewer than 34 ticks (0x81B0) have elapsed since the last build, schedule it with delay 35,
 * else record the tick and tail-jump straight into 0x13346. No qualifying slot -> return. Offline structural
 * description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    int      (*arm_trigger)(void);                                              /* 0x135E6 */
    uint32_t (*ticks)(void);                                                    /* 0x81B0 */
    void     (*build_now)(void);                                                /* 0x13346 (tail) */
    void     (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);  /* 0x9124 (tail) */
    void     (*deferred_build)(void);                                           /* 0x13346 as scheduled fn */
} r2_env_t;

/* last_tick points at gp[344] */
void refresh_status2_throttled(const r2_env_t *e, const slot_t *table, uint32_t *last_tick) {
    int armed = e->arm_trigger();

    int needs = (table[0].id != 0xFFFEu && table[0].flag == 0) ||
                (table[1].id != 0xFFFEu && table[1].flag == 0);
    if (!needs)
        return;

    if (armed) {
        e->schedule(e->deferred_build, 0, 100, 0);
        return;
    }

    uint32_t t = e->ticks();
    if ((uint32_t)(t - *last_tick) <= 34u) {
        e->schedule(e->deferred_build, 0, 35, 0);   /* too soon: defer */
    } else {
        *last_tick = t;
        e->build_now();                             /* enough elapsed: build now */
    }
}
