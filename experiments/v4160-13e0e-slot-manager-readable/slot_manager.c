/* Readable C for original v4.1.60 function at 0x13E0E..0x13E96 (image base 0x8000).
 * A 2-slot key-slot manager over the descriptor table at 0x2000C794 (the same table 0x82D2 scans).
 * Each slot is { uint16 key@2, uint8 flag@4, uint8 pad@5 } at stride 4 (slot0 @base, slot1 @base+4,
 * so the keys sit at base+2 and base+6). 0xFFFE marks a free slot. Offline structural description.
 *
 *   0x13E0E(key, mode):
 *     mode 2 (add)   : store key into the first free slot (flag=0, pad=0); no space -> no-op.
 *     mode 1 (mark)  : find the slot whose key == key, set its flag = 1 (pad=0); no match -> no-op.
 *     else (remove)  : find the slot whose key == key, set its key = 0xFFFE (flag=0, pad=0).
 */
#include <stdint.h>

#define SLOT_FREE 0xFFFEu

typedef struct {
    uint16_t key;    /* +0 within slot (base+2 / base+6) */
    uint8_t  flag;   /* +2 within slot (base+4 / base+8) */
    uint8_t  pad;    /* +3 within slot (base+5 / base+9) */
} key_slot_t;

extern key_slot_t g_slots[2];   /* at 0x2000C794 + 2, stride 4 */

#define MODE_ADD  2u
#define MODE_MARK 1u

void slot_manager_13e0e(uint32_t key, uint32_t mode) {
    uint16_t k = (uint16_t)key;

    if (mode == MODE_ADD) {
        if (g_slots[0].key == SLOT_FREE) {
            g_slots[0].key = k; g_slots[0].flag = 0; g_slots[0].pad = 0;
        } else if (g_slots[1].key == SLOT_FREE) {
            g_slots[1].key = k; g_slots[1].flag = 0; g_slots[1].pad = 0;
        }
        return;
    }

    if (mode == MODE_MARK) {
        if (g_slots[0].key == k) {
            g_slots[0].flag = 1; g_slots[0].pad = 0;
        } else if (g_slots[1].key == k) {
            g_slots[1].flag = 1; g_slots[1].pad = 0;
        }
        return;
    }

    /* remove */
    if (g_slots[0].key == k) {
        g_slots[0].key = SLOT_FREE; g_slots[0].flag = 0; g_slots[0].pad = 0;
    } else if (g_slots[1].key == k) {
        g_slots[1].key = SLOT_FREE; g_slots[1].flag = 0; g_slots[1].pad = 0;
    }
}
