/* Readable C for original v4.1.60 0x13C4E..0x13CDA (image base 0x8000): rate-limited status refresh. If a table slot
 * (0x2000C794) is active with flag (+5) == 1, read a tick counter (0x81B0); if at least 34 ticks have NOT yet elapsed
 * since the last refresh (stored at gp[340]), schedule a deferred refresh of the status builder 0x137C0 (delay 35);
 * otherwise record the new tick and tail-jump straight into 0x137C0 to refresh now. No qualifying slot -> return.
 * Offline structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    uint32_t (*ticks)(void);                                                /* 0x81B0 */
    void (*refresh_now)(void);                                              /* 0x137C0 (tail) */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);  /* 0x9124 (tail) */
    void (*deferred_refresh)(void);                                         /* 0x137C0 as scheduled fn */
} rt_env_t;

/* last_tick points at gp[340] */
void refresh_status_throttled(const rt_env_t *e, const slot_t *table, uint32_t *last_tick) {
    int act = 0;
    if (table[0].id != 0xFFFEu && table[0].flag == 1 && table[0].active != 0)
        act = 1;
    else if (table[1].id != 0xFFFEu && table[1].flag == 1 && table[1].active != 0)
        act = 1;
    if (!act)
        return;

    uint32_t t = e->ticks();
    if ((uint32_t)(t - *last_tick) <= 34u) {
        e->schedule(e->deferred_refresh, 0, 35, 0);   /* too soon: defer */
    } else {
        *last_tick = t;
        e->refresh_now();                             /* enough elapsed: refresh immediately */
    }
}
