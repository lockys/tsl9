/* Readable C for original v4.1.60 0x8A56..0x8B6C (image base 0x8000): build a 0x55 0x7F frame in a slot buffer.
 * Counterpart of the parser at 0x888C. Slot records are 1062 bytes at 0x20002000+0x8AD6+1718; the frame is
 * written at record+6:  55 7F cmd len_hi len_lo payload[len] checksum  (checksum = 8-bit sum of cmd..payload).
 * record+2 (u16) = len+6 (frame size), record+4 (u16) = 0 (bytes sent); then the provider at *(0x40050) is
 * tail-called with (byte@GP+148+4*slot, 1). Slot is chosen by id (u16 @GP+150 or @GP+154, 0xFFFE = unused) after the
 * provider at *(0x4013C)(id, GP+128) returns 1. */
#include <stdint.h>

#define MAX_PAYLOAD 1039u
#define SLOT_STRIDE 1062u
enum { NO_SLOT = -1 };

typedef uint32_t (*query_fn)(uint32_t id, void *gp128);             /* *(0x4013C) */
typedef void (*notify_fn)(uint32_t slot_byte, uint32_t one);          /* *(0x40050), tail call */

/* slots: base of the 2 records. Returns the chosen slot (0/1) or NO_SLOT when nothing was queued. */
int frame_send(uint32_t id, uint32_t cmd, const uint8_t *data, uint32_t len,
               uint16_t id0, uint16_t id1, uint8_t *slots, void *gp128,
               const uint8_t slot_byte[2][4], query_fn query, notify_fn notify) {
    int slot = NO_SLOT;
    if (len > MAX_PAYLOAD) return NO_SLOT;
    if (id0 == id && id != 0xFFFEu && query(id, gp128) == 1u) slot = 0;
    else if (id1 == id && id != 0xFFFEu && query(id, gp128) == 1u) slot = 1;
    if (slot == NO_SLOT) return NO_SLOT;
    uint8_t *rec = slots + (uint32_t)slot * SLOT_STRIDE;
    uint8_t *f = rec + 6;
    uint8_t sum = (uint8_t)(cmd + (len >> 8) + (len & 0xffu));
    f[0] = 0x55; f[1] = 0x7F; f[2] = (uint8_t)cmd; f[3] = (uint8_t)(len >> 8); f[4] = (uint8_t)len;
    for (uint32_t i = 0; (uint16_t)i < len; i++) { f[5 + i] = data[i]; sum = (uint8_t)(sum + data[i]); }
    f[5 + len] = sum;
    rec[2] = (uint8_t)(len + 6u); rec[3] = (uint8_t)((len + 6u) >> 8);
    rec[4] = 0; rec[5] = 0;
    notify(slot_byte[slot][0], 1u);
    return slot;
}
