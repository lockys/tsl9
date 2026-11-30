/* Readable C for original v4.1.60 0x10D9A..0x10DCA (image base 0x8000): find the first free slot among three. Each
 * slot has a 16-bit id field (0xFFFE marks an empty slot); the ids live at 0x2000BFEE, 0x2000BFFA, 0x2000C006 (a
 * 3-entry, 12-byte-stride slot table). Returns the index 0/1/2 of the first empty slot, or 3 if all are occupied.
 * Offline structural description only. */
#include <stdint.h>

#define SLOT_ID(i) (*(volatile uint16_t *)(0x2000BFEEu + (i) * 12u))
#define EMPTY 0xFFFEu

uint32_t free_slot_find_10d9a(void) {
    if (SLOT_ID(0) == EMPTY)
        return 0;
    if (SLOT_ID(1) == EMPTY)
        return 1;
    if (SLOT_ID(2) == EMPTY)
        return 2;
    return 3;
}
