/* Readable C for original v4.1.60 0x178F8..0x17946 (image base 0x8000): build a fixed 7-byte record and append it to
 * the ring buffer via 0x1787C. Entry 0x178F8 loads provider slot +72 (fill). The body zeroes a 7-byte local buffer,
 * then masks-and-ORs fixed constants into its fields (the masks are no-ops on the zeroed buffer, so the result is
 * constant), yielding the record bytes { 00, 0C, 00, FF, 00, 1F, 80 }:
 *   word[0] = (0 & 0x3FF) | 0xFF000C00 = 0xFF000C00
 *   half[4] = (0 & 0xE000) | 0x1F00    = 0x1F00
 *   byte[6] = 0 | 0x80                 = 0x80
 * then 0x1787C(&record). This is the periodic "keepalive"/status record producer scheduled by 0x17BC4.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void *(*fill)(void *dst, int val, uint32_t n);  /* provider +72 */
    void (*ring_append_1787c)(const void *record);  /* 0x1787C */
} br_env_t;

void build_record_178f8(const br_env_t *e) {
    uint8_t rec[7];
    e->fill(rec, 0, 7);

    /* word[0] low 10 bits kept (0) then OR 0xFF000C00 */
    rec[0] = 0x00; rec[1] = 0x0C; rec[2] = 0x00; rec[3] = 0xFF;
    /* half[4] top 3 bits kept (0) then OR 0x1F00 */
    rec[4] = 0x00; rec[5] = 0x1F;
    /* byte[6] OR 0x80 */
    rec[6] = 0x80;

    e->ring_append_1787c(rec);
}
