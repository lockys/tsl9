/* Readable C for original v4.1.60 0x13BA6..0x13BD0 (image base 0x8000): looks up a slot in the table at RAM
 * 0x2000C794 by id and, if found, stores `val` into that slot's flag byte (+5). Slot 0 id is at base+2 (flag +5),
 * slot 1 id at base+6 (flag +9). No match -> no change. Offline structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

void set_slot_flag(uint8_t *table_base, uint16_t id, uint8_t val) {
    slot_t *s0 = (slot_t *)(table_base + 2);
    slot_t *s1 = (slot_t *)(table_base + 6);

    if (id == s0->id)
        s0->flag = val;
    else if (id == s1->id)
        s1->flag = val;
}
