/* Readable C for original v4.1.60 0x082A8..0x082D0 (image base 0x8000): copy a 12-byte slot entry to or from the slot
 * table at RAM 0x2000C1B8. This is the accessor many command dispatchers use to read/write message slots
 * (e.g. 0x82A8(1, cmd, &buf) reads slot `cmd`). Offline structural description only.
 *   slot = &table[idx];                                  // table[] : 12-byte entries at 0x2000C1B8
 *   if (dir != 0) provider+76(buf, slot, 12);            // read:  slot -> buf
 *   else          provider+76(slot, buf, 12);            // write: buf  -> slot */
#include <stdint.h>

typedef struct { uint8_t bytes[12]; } slot_t;
#define SLOT_TABLE ((volatile slot_t *)0x2000C1B8u)

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);  /* provider +76 (tail) */
} sc_env_t;

void slot_copy_082a8(const sc_env_t *e, uint32_t dir, uint32_t idx, void *buf) {
    volatile slot_t *slot = &SLOT_TABLE[idx];
    if (dir != 0)
        e->copy(buf, (const void *)slot, 12);   /* read  */
    else
        e->copy((void *)slot, buf, 12);         /* write */
}
