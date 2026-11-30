/* Readable C for original v4.1.60 0x10D9A..0x10DCA (image base 0x8000): finds the first free slot among three slot
 * records (id halfwords at RAM 0x2000BFEE, 0x2000BFFA, 0x2000C006; a slot is free when its id == 0xFFFE). Returns the
 * index of the first free slot (0, 1 or 2), or 3 if none is free. Offline structural description only. */
#include <stdint.h>

#define EMPTY 0xFFFEu

/* ids points at the three slot-id halfwords (stride 12 bytes in the original). */
uint32_t find_free_slot(const uint16_t *id0, const uint16_t *id1, const uint16_t *id2) {
    if (*id0 == EMPTY) return 0;
    if (*id1 == EMPTY) return 1;
    if (*id2 == EMPTY) return 2;
    return 3;
}
