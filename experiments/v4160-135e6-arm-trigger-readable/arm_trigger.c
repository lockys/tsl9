/* Readable C for original v4.1.60 0x135E6..0x1365E (image base 0x8000): if either of the two slots in the table at
 * RAM 0x2000C794 is present and active, set the pending flag (table[0] = 1) and schedule the clear-flag callback at
 * 0x1333C to run after 300 ticks via the scheduler 0x9124, returning 1; otherwise return 0 and do nothing. Offline
 * structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t f4; uint8_t f5; } slot_t;   /* +2 id, +4 active, +5 present */

typedef struct {
    /* scheduler: run `fn` after `delay` ticks; returns nonzero on success (result unused here) */
    uint32_t (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);
    void (*clear_flag)(void);   /* 0x1333C */
} tr_env_t;

#define EMPTY 0xFFFEu

/* table points at RAM 0x2000C794; slot 0 fields at +2/+4/+5, slot 1 at +6/+8/+9; flag byte is table_base[0]. */
int arm_pending_clear(const tr_env_t *e, uint8_t *table_base) {
    const slot_t *s0 = (const slot_t *)(table_base + 2);
    const slot_t *s1 = (const slot_t *)(table_base + 6);

    int act = 0;
    if (s0->id != EMPTY && s0->f5 != 0 && s0->f4 != 0)
        act = 1;
    else if (s1->id != EMPTY && s1->f5 != 0 && s1->f4 != 0)
        act = 1;

    if (!act)
        return 0;

    table_base[0] = 1;                                   /* mark pending */
    e->schedule(e->clear_flag, 0, 300, 0);               /* auto-clear after 300 ticks */
    return 1;
}
