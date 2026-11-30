/* Readable C for original v4.1.60 0x09124.. (image base 0x8000): the scheduler ADD/REPLACE primitive — the pair of the
 * cancel 0x090B0. It manages the same 15-entry timer table at RAM 0x2000BE08. Args: (cb, flag, delay_ticks, ctx).
 * Offline structural description only.
 *
 * Two primary paths are differentially verified:
 *   delay == 0 and a free slot exists  -> add to the free slot and notify provider+80 (immediate queue):
 *       entry[i] = { .flag = 0, .cb = cb, .ctx = ctx };  tail provider+80(gp[166], 1 << i);
 *   delay != 0 and an entry with the same cb exists (flag != 0) -> replace it and schedule a timer:
 *       if (entry[j].ctx != 0) provider+104(entry[j].ctx);     // free the old context
 *       entry[j].flag = (uint8)flag;  entry[j].ctx = ctx;
 *       tail provider+556(gp[166], 1 << j, delay * 1000 / 625); // delay converted ms->ticks
 * (When delay==0 but no free slot, or no matching cb, the firmware falls through to further sub-paths, transcribed
 * structurally and not differentially tested here.) */
#include <stdint.h>
#include <stddef.h>

typedef struct { uint8_t flag; uint8_t pad[3]; void (*cb)(void); void *ctx; } timer_entry_t;
#define TIMER_TABLE ((volatile timer_entry_t *)0x2000BE08u)

typedef struct {
    void (*free_104)(void *ctx);                                  /* provider +104 */
    void (*notify_80)(uint32_t a0, uint32_t mask);               /* provider +80 (tail)  */
    void (*arm_556)(uint32_t a0, uint32_t mask, uint32_t ticks); /* provider +556 (tail) */
    uint8_t gp166;
} sch_env_t;

void schedule_09124(const sch_env_t *e, void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx) {
    if (delay == 0) {
        for (int i = 0; i < 15; i++) {
            if (TIMER_TABLE[i].cb == 0) {               /* free slot */
                TIMER_TABLE[i].flag = 0;
                TIMER_TABLE[i].cb = cb;
                TIMER_TABLE[i].ctx = ctx;
                e->notify_80(e->gp166, (uint16_t)(1u << i));   /* tail */
                return;
            }
        }
        /* no free slot: falls through to the replace path (structural) */
    }

    for (int j = 0; j < 15; j++) {
        if (TIMER_TABLE[j].cb == cb) {                  /* existing entry with same callback */
            if (TIMER_TABLE[j].ctx != 0)
                e->free_104(TIMER_TABLE[j].ctx);
            TIMER_TABLE[j].flag = (uint8_t)flag;
            TIMER_TABLE[j].ctx = ctx;
            uint32_t ticks = (delay * 1000u) / 625u;
            if (flag != 0)
                e->arm_556(e->gp166, (uint16_t)(1u << j), ticks);  /* tail */
            /* else: flag==0 sub-path (structural) */
            return;
        }
    }
    /* no matching entry: further sub-path (structural) */
}
