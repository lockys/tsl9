/* Readable C for original v4.1.60 0x13E0E..0x13E96 (image base 0x8000): manages the two-slot table at RAM 0x2000C794
 * (each slot: +2 id(u16), +4 active(u8), +5 flag(u8)). Operation selected by `op`:
 *   op 0 (remove):   find the slot whose id == `id`; set id=0xFFFE, active=0, flag=0.
 *   op 1 (activate): find the slot whose id == `id`; set active=1, flag=0.
 *   op 2 (insert):   place `id` into the first empty slot (id==0xFFFE); set active=0, flag=0.
 * Slot 0 is checked before slot 1; if nothing matches/fits, the table is left unchanged. Offline structural
 * description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

#define EMPTY 0xFFFEu

void slot_table_op(uint8_t *table_base, uint16_t id, uint32_t op) {
    slot_t *s0 = (slot_t *)(table_base + 2);
    slot_t *s1 = (slot_t *)(table_base + 6);

    if (op == 2) {                       /* insert into first empty slot */
        if (s0->id == EMPTY) {
            s0->id = id; s0->active = 0; s0->flag = 0;
        } else if (s1->id == EMPTY) {
            s1->id = id; s1->active = 0; s1->flag = 0;
        }
        return;
    }

    slot_t *m = (s0->id == id) ? s0 : (s1->id == id) ? s1 : (slot_t *)0;
    if (m == (slot_t *)0)
        return;

    if (op == 1) {                       /* activate */
        m->active = 1;
        m->flag = 0;
    } else {                             /* op 0: remove */
        m->id = (uint16_t)EMPTY;
        m->active = 0;
        m->flag = 0;
    }
}
