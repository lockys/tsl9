/* Readable C for original v4.1.60 0x85C8..0x8614 (image base 0x8000).
 * GP-relative state: u16 id_a @GP+150, u16 id_b @GP+154, per-slot byte @GP+148+4*slot.
 * Tail-calls the provider at *(0x40058)(slot_byte, 4, 4800) unless the guard rejects. */
#include <stdint.h>

typedef void (*provider_fn)(uint32_t arg0, uint32_t arg1, uint32_t arg2);   /* *(0x40058), tail call */

/* Returns 1 if the provider was called. `slot_bytes[i]` = byte at GP+148+4*i. */
int func_85c8(uint32_t id, uint32_t a1, uint32_t a2, uint32_t a3,
              uint16_t id_a, uint16_t id_b, const uint8_t slot_bytes[2][4],
              provider_fn provider) {
    uint32_t slot;
    if (id_a == id) slot = 0;
    else if (id_b == id) slot = 1;
    else return 0;
    uint32_t d = (uint16_t)(a1 - 12u);
    if (d <= 12u && a2 == 0 && a3 == 200u) return 0;       /* 0xC8 with in-range a1 and a2==0: suppressed */
    provider(slot_bytes[slot][0], 4u, 4800u);
    return 1;
}
