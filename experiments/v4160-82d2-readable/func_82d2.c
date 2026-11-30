/* Readable C for original v4.1.60 0x82D2..0x838E (image base 0x8000).
 * Walks the first two 4-byte table entries; for a matching entry it builds a 2-byte header from
 * the message `m`, copies m[2] payload bytes (from m+3) via the provider at *(0x4004C),
 * then calls 0x8A56(entry id, 192, header, m[2]+2).  Returns the last matching entry's byte 4 (0 if none). */
#include <stdint.h>

typedef void (*copy_fn)(uint8_t *dst, const uint8_t *src, uint32_t n);        /* *(0x4004C) */
typedef void (*send_fn)(uint32_t id, uint32_t kind, const uint8_t *hdr, uint32_t len); /* 0x8A56 */
/* Table entries have stride 4 but are read at +2 (u16 id, 0xFFFE = unused), +4 (u8) and +5 (u8), so they overlap. */

uint32_t func_82d2(const uint8_t *m, const uint8_t *table, copy_fn copy, send_fn send) {
    uint32_t result = 0;
    for (uint32_t i = 0; i < 2; i++) {
        const uint8_t *e = table + 4u * i;
        uint16_t id = (uint16_t)(e[2] | (e[3] << 8));
        if (id != 0xFFFE && e[5] == 2 && e[4] != 0) {
            result = e[4];
            if (m[2] <= 8) {
                uint16_t w = (uint16_t)(m[0] | (m[1] << 8));
                uint8_t buf[2 + 8];
                buf[1] = (uint8_t)w;
                buf[0] = (uint8_t)((w >> 8) | (m[11] << 4));
                copy(buf + 2, m + 3, m[2]);
                send(id, 192, buf, (uint32_t)m[2] + 2u);
            }
        }
    }
    return result;
}
